import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import backup
import crud
import emailer
import models
import notifier
import tenancy

logger = logging.getLogger("scheduler")
TZ = "Europe/Berlin"


def _parse_hhmm(value: str, default=(6, 0)):
    try:
        h, m = value.split(":")
        return int(h), int(m)
    except Exception:
        return default


def run_weekly_report(tenant_id, only_user=None):
    """Verschickt den wöchentlichen Einsatz-Report eines Mandanten per Mail an
    dessen Report-Empfänger und über die eingeschalteten Kanäle (Telegram,
    Signal) an dessen Benutzer.

    Mit only_user geht der Report nur an diesen Benutzer (Test aus dem Profil),
    Rückgabe ist dann die Ergebnisliste von notifier.send_to_user.
    """
    if tenant_id is None:
        return []
    db = tenancy.tenant_session(tenant_id)
    try:
        settings = crud.get_settings(db)
        data = crud.weekly_report_data(db)

        if only_user is not None:
            return notifier.send_to_user(only_user, weekly_report_notification(data))

        admin_email = settings.admin_email
        if admin_email:
            emailer.send_mail(admin_email, settings.weekly_report_subject, weekly_report_mail_body(settings, data))
        else:
            logger.warning("Mandant %s: kein Report-Empfänger gesetzt, überspringe Wochenreport per Mail", tenant_id)

        notification = weekly_report_notification(data)
        for user in db.query(models.User).filter(models.User.notify_channels != "").all():
            notifier.send_to_user(user, notification)
    except Exception:
        logger.exception("Fehler beim wöchentlichen Report (Mandant %s)", tenant_id)
    finally:
        db.close()


def weekly_report_mail_body(settings, data) -> str:
    lines = [settings.weekly_report_intro.rstrip(), ""]
    lines.append(f"Einsätze (letzte 7 Tage): {data['count']}")
    lines.append(f"Gesamtstunden: {data['total_hours']}")
    lines.append("")
    lines.append("Einzelne Einsätze:")
    if data["rows"]:
        for r in data["rows"]:
            lines.append(
                f"  - #{r.nummer} {r.start.strftime('%d.%m.%Y %H:%M')} "
                f"{r.ort} – {r.alarmierung} ({r.art.value})"
            )
    else:
        lines.append("  -")
    return "\n".join(lines)


def weekly_report_notification(data) -> notifier.Notification:
    """Kurzfassung für Messenger (Telegram, Signal)."""
    lines = [
        "Elite Wochenreport (letzte 7 Tage)",
        f"Einsätze: {data['count']}",
        f"Gesamtstunden: {data['total_hours']}",
    ]
    for r in data["rows"]:
        lines.append(f"#{r.nummer} {r.start.strftime('%d.%m. %H:%M')} {r.ort} – {r.alarmierung}")
    return notifier.Notification(
        kind="wochenreport",
        text="\n".join(lines),
    )


def run_atemschutz_reminders(tenant_ids=None):
    """Täglich: Erinnerungen aus dem Atemschutzpass (Issue #32) und zu Führerscheinen
    aus der Personalakte (Issue #41) an alle Benutzer
    des Mandanten mit eingeschalteten Kanälen und per Mail an den Report-Empfänger."""
    import atemschutz
    import personalakte

    if tenant_ids is None:
        db = tenancy.system_session()
        try:
            tenant_ids = [t.id for t in db.query(models.Tenant).all()]
        finally:
            db.close()
    for tenant_id in tenant_ids:
        db = tenancy.tenant_session(tenant_id)
        try:
            lines = [atemschutz.reminder_text(c) for c in atemschutz.due_reminders(db)]
            # Führerscheine aus der Personalakte (Issue #41)
            lines += [personalakte.reminder_text(d) for d in personalakte.due_reminders(db)]
            if not lines:
                continue
            text = "\n".join(lines)
            notification = notifier.Notification(kind="atemschutz", text=text)
            for user in db.query(models.User).filter(models.User.notify_channels != "").all():
                notifier.send_to_user(user, notification)
            settings = crud.get_settings(db)
            if settings.admin_email:
                emailer.send_mail(settings.admin_email, "Atemschutz und Führerschein: Fristen", text)
        except Exception:
            logger.exception("Fehler bei den Atemschutz-Erinnerungen (Mandant %s)", tenant_id)
        finally:
            db.close()


def run_jahresrueckblick():
    """Jahresrückblick (Issue #43), siehe jahresrueckblick.run_yearly."""
    import jahresrueckblick
    from main import APP_VERSION

    jahresrueckblick.run_yearly(APP_VERSION)


def run_backup_job():
    db = tenancy.tenant_session(None)  # globale Einstellungen
    try:
        settings = crud.get_settings(db)
        backup.run_backup(retention=settings.backup_retention)
    except Exception:
        logger.exception("Fehler beim automatischen Backup")
    finally:
        db.close()


def reschedule(scheduler: BackgroundScheduler):
    """Liest die aktuellen Einstellungen und setzt alle Cron-Jobs entsprechend
    neu: das globale Backup und je Mandant einen Wochenreport."""
    db = tenancy.tenant_session(None)
    try:
        global_settings = crud.get_settings(db)
        backup_time = global_settings.backup_time
    finally:
        db.close()

    db = tenancy.system_session()
    try:
        tenant_settings = [
            (s.tenant_id, s.weekly_report_day, s.weekly_report_time)
            for s in db.query(models.Settings).filter(models.Settings.tenant_id.isnot(None)).all()
        ]
    finally:
        db.close()

    wanted = set()
    for tenant_id, day, time in tenant_settings:
        job_id = f"weekly_report_{tenant_id}"
        wanted.add(job_id)
        h, m = _parse_hhmm(time, (7, 0))
        scheduler.add_job(
            run_weekly_report,
            CronTrigger(day_of_week=day, hour=h, minute=m, timezone=TZ),
            args=[tenant_id],
            id=job_id,
            replace_existing=True,
        )
    for job in scheduler.get_jobs():
        if job.id.startswith("weekly_report") and job.id not in wanted:
            job.remove()

    scheduler.add_job(
        run_atemschutz_reminders,
        CronTrigger(hour=8, minute=0, timezone=TZ),
        id="atemschutz_reminders",
        replace_existing=True,
    )

    scheduler.add_job(
        run_jahresrueckblick,
        CronTrigger(hour=9, minute=0, timezone=TZ),
        id="jahresrueckblick",
        replace_existing=True,
    )

    h, m = _parse_hhmm(backup_time, (3, 0))
    scheduler.add_job(
        run_backup_job,
        CronTrigger(hour=h, minute=m, timezone=TZ),
        id="backup_job",
        replace_existing=True,
    )

    logger.info(
        "Zeitplan aktualisiert: %d Wochenreport(s), Backup=%s", len(wanted), backup_time,
    )


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=TZ)
    scheduler.start()
    reschedule(scheduler)
    return scheduler
