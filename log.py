#file writes and reviews events for the helpdesk app

#code adapted form Cloud Application Development module CRUD application lab
import logging
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

import click


#code adapted from Lecture 5 Lab Student Starter: ex4_codes.py line 13
#original: log = logging.getLogger("invoicing.approval")
#named logger so auth.py and tickets.py can write to the same security log.
log = logging.getLogger("helpdesk.security")

#adapted from Lecture 5 Authentication Authorization Session Management
# slide 24 of "Logging Authentication Events", recommends recording the time in UTC
#Z at the end of each timestamp identifies it as UTC
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

#keep up to three older log files when the current file fills up
BACKUP_COUNT = 3


def configure_security_log(app):
    #store log in Flask's instance folder alongside the local database
    directory = Path(app.instance_path)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "security.log"

    #adapted from Cloud CRUD app line 8
    #original: logging.basicConfig(filename='server.log', encoding='utf-8', level=logging.DEBUG)
    #adapted the idea of writing UTF-8 logs to a file. The Helpdesk uses a rotating handler so it starts a new file at around one megabyte
    handler = RotatingFileHandler(
        path,
        maxBytes=1_000_000,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )

    #each line starts with the UTC timestamp and severity, followed by the event
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(message)s",
        TIME_FORMAT,
    )
    formatter.converter = time.gmtime
    handler.setFormatter(formatter)

    #INFO includes successful sign-ins and sign-outs
    #WARNING and ERROR events are also recorded because they have higher severity
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False  #avoid sending a second copy to the root logger

    # This command is run locally with:python -m flask --app app monitor-security
    @app.cli.command("monitor-security")
    def monitor_security():
        #Count failed sign ins and access denials in the last ten minutes

        #use same UTC format as the log
        #every field has a fixed width and the timestamps sort in date order.
        now = datetime.now(timezone.utc)
        start = (now - timedelta(minutes=10)).strftime(TIME_FORMAT)
        end = now.strftime(TIME_FORMAT)

        #count failed sign ins separately for each recorded user ID
        #access denials, such as a student trying to update a ticket status are counted separately from incorrect passwords
        failures = Counter()
        denied = 0

        #recent event may be in security.log.1 if the log just rotated
        files = [path]
        for number in range(1, BACKUP_COUNT + 1):
            files.append(directory / f"security.log.{number}")

        for file in files:
            try:
                stream = file.open(encoding="utf-8")
            except FileNotFoundError:
                #new installation may only have the current log
                continue

            with stream:
                for line in stream:
                    fields = line.split()
                    if len(fields) < 4:
                        continue

                    #read timestamp, severity, event name and user ID
                    stamp, level, event, actor = fields[:4]

                    #count only warnings recorded during this review period
                    if level != "WARNING" or not start <= stamp <= end:
                        continue

                    if event == "login_failed":
                        failures[actor] += 1
                    elif event == "access_denied":
                        denied += 1

        #show totals even when there were no failures or denials
        total = sum(failures.values())
        click.echo(
            f"Last 10 minutes: {total} failed sign-ins, "
            f"{denied} access denials."
        )

        #Lecture 5, slide 24, recommends alerting on repeated sign-in failures.
        #five failures in ten minutes is the threshold
        if total >= 5:
            click.echo("ALERT: at least 5 failed sign-ins across the helpdesk.")

        #show eparate alert when five failures target one known account
        #unknown emails share one label
        for actor, count in failures.most_common():
            if count >= 5 and actor != "user_id=unknown":
                click.echo(f"ALERT: {count} failed sign-ins for {actor}.")