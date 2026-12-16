#!/usr/bin/env python3
"""Contrasta próximos cruces de Champions y detecta cambios publicables."""

import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from .update_calendar import (
    DEFAULT_SOURCE,
    build_calendar,
    event_label,
    parse_events,
    property_value,
    read_source,
)


PUBLIC_SITE = "https://aleafe21.github.io/real-madrid-calendario"
MADRID_ID = "50051"
UEFA_MATCHES = "https://match.uefa.com/v5/matches"


def read_uefa_matches(today):
    season = today.year + (today.month >= 7)
    url = f"{UEFA_MATCHES}?competitionId=1&seasonYear={season}&limit=100&offset=0&teamId={MADRID_ID}"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urlopen(request, timeout=20) as response:
        matches = json.load(response)
    if not isinstance(matches, list):
        raise ValueError("UEFA devolvió un formato inesperado")
    return matches


def normalize_name(name):
    letters = unicodedata.normalize("NFKD", name.casefold())
    plain = "".join(character for character in letters if not unicodedata.combining(character))
    return " ".join(re.findall(r"[a-z0-9]+", plain))


def team_names(team):
    names = {team["internationalName"]}
    for field in ("displayName", "displayOfficialName", "shortName", "displayTeamCode"):
        translations = team.get("translations", {}).get(field, {})
        names.update(translations[lang] for lang in ("ES", "EN") if translations.get(lang))
    return {normalize_name(name) for name in names}


def missing_fixtures(matches, calendar, today):
    club_fixtures = set()
    for event in parse_events(calendar):
        if "champions league" not in (property_value(event, "DESCRIPTION") or "").casefold():
            continue
        home, separator, away = event_label(event).partition(" vs ")
        if separator:
            club_fixtures.add((normalize_name(home), normalize_name(away), property_value(event, "DTSTART")))

    missing = []
    for match in matches:
        if match["status"] != "UPCOMING":
            continue
        home, away = match["homeTeam"], match["awayTeam"]
        if MADRID_ID not in {str(home["id"]), str(away["id"])}:
            continue
        kickoff = match.get("kickOffTime", {})
        if not kickoff.get("date") or date.fromisoformat(kickoff["date"]) < today:
            continue
        day = kickoff["date"].replace("-", "")
        if kickoff.get("dateTime"):
            instant = datetime.fromisoformat(kickoff["dateTime"])
            if instant.tzinfo is None:
                raise ValueError("UEFA devolvió un horario sin zona horaria")
            instant = instant.astimezone(timezone.utc)
            expected = instant.strftime("%Y%m%dT%H%M%SZ")
            when = instant.strftime("%Y-%m-%d %H:%M UTC")
        else:
            expected, when = day, kickoff["date"]
        home_names, away_names = team_names(home), team_names(away)
        if not any(
            club_home in home_names and club_away in away_names
            and (start == expected or (expected == day and start and start.startswith(day)))
            for club_home, club_away, start in club_fixtures
        ):
            missing.append(f'{home["internationalName"]} vs {away["internationalName"]} ({when})')
    return missing


def report(lines):
    output = "\n".join(lines) + "\n"
    print(output, end="")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary).open("a", encoding="utf-8") as stream:
            stream.write(output)


def main():
    published = read_source(f"{PUBLIC_SITE}/real-madrid.ics")
    status = json.loads(read_source(f"{PUBLIC_SITE}/status.json"))
    if status.get("status") != "ok" or status.get("published_events") != len(parse_events(published)):
        raise ValueError("El calendario público y su estado no coinciden")
    calendar, changes, _ = build_calendar(read_source(DEFAULT_SOURCE), published)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write(f"publish={str(changes.has_changes).lower()}\n")

    lines = ["## Revisión mensual de Champions League", ""]
    if changes.has_changes:
        lines.append(f"Feed oficial con cambios pendientes: {len(changes.added)} altas, "
                     f"{len(changes.modified)} cambios y {len(changes.removed)} bajas.")
    else:
        lines.append("El calendario público ya coincide con el del club.")
    today = datetime.now(timezone.utc).date()
    try:
        missing = missing_fixtures(read_uefa_matches(today), calendar.decode("utf-8"), today)
    except (OSError, ValueError, KeyError, TypeError) as error:
        report([*lines, "", f"No se pudo verificar UEFA: {error}"])
        return 1
    if missing:
        report([*lines, "", "Cruces con fecha u horario de UEFA pendientes en el feed del club:",
                *(f"- {match}" for match in missing)])
        return 1
    report([*lines, "", "Sin discrepancias en los próximos cruces confirmados por UEFA."])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
