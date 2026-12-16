import unittest
from datetime import date, datetime, timezone
from hashlib import sha256
from unittest.mock import patch

from scripts import review_champions as review
from scripts.review_champions import missing_fixtures
from scripts.update_calendar import render_calendar


class ChampionsReviewTests(unittest.TestCase):
    today = date(2027, 1, 1)
    match = {
        "status": "UPCOMING",
        "homeTeam": {
            "id": "52747",
            "internationalName": "Shakhtar",
            "translations": {"displayName": {"ES": "Shakhtar Donetsk"}},
        },
        "awayTeam": {"id": "50051", "internationalName": "Real Madrid"},
        "kickOffTime": {"date": "2027-01-27", "dateTime": "2027-01-27T20:00:00Z"},
    }

    def calendar(self, start):
        return render_calendar([[
            "SUMMARY:🏟⚽ Shakhtar Donetsk vs Real Madrid",
            "DESCRIPTION:Champions League",
            f"DTSTART{start}",
        ]]).decode("utf-8")

    def test_confirmed_fixture_matches_uefa_alias(self):
        calendar = self.calendar(":20270127T200000Z")
        self.assertEqual(missing_fixtures([self.match], calendar, self.today), [])

    def test_missing_fixture_or_kickoff_change_is_reported(self):
        for calendar in (render_calendar([]).decode("utf-8"), self.calendar(":20270127T190000Z")):
            with self.subTest(calendar=calendar):
                self.assertEqual(missing_fixtures([self.match], calendar, self.today), [
                    "Shakhtar vs Real Madrid (2027-01-27 20:00 UTC)",
                ])

    def test_date_without_kickoff_accepts_the_clubs_confirmed_day(self):
        no_time = {**self.match, "kickOffTime": {"date": "2027-01-27"}}
        calendar = self.calendar(";VALUE=DATE:20270127")
        self.assertEqual(missing_fixtures([no_time], calendar, self.today), [])
        self.assertEqual(len(missing_fixtures([self.match], calendar, self.today)), 1)

    def test_daily_alert_uses_public_calendar_and_a_stable_key(self):
        clock = datetime(2027, 1, 1, tzinfo=timezone.utc)
        old_calendar = self.calendar(";VALUE=DATE:20270127")
        with (
            patch.object(review, "datetime", wraps=datetime) as server_time,
            patch.object(review, "read_source", return_value=old_calendar) as source,
            patch.object(review, "read_uefa_matches", return_value=[self.match]),
            patch.object(review, "set_workflow_output") as output,
            patch.object(review, "report") as report,
        ):
            server_time.now.return_value = clock
            self.assertEqual(review.main(alert_public=True), 0)
            source.assert_called_once_with(f"{review.PUBLIC_SITE}/real-madrid.ics")
            expected = "Shakhtar vs Real Madrid (2027-01-27 20:00 UTC)"
            output.assert_called_once_with("alert_key", sha256(expected.encode("utf-8")).hexdigest())
            self.assertIn(f"- {expected}", report.call_args.args[0])

    def test_unavailable_uefa_fails_monthly_review_without_a_false_date_alert(self):
        calendar = self.calendar(":20270127T200000Z")
        with (
            patch.object(review, "read_uefa_matches", side_effect=TimeoutError("sin respuesta")),
            patch.object(review, "set_workflow_output") as output,
            patch.object(review, "report"),
        ):
            self.assertEqual(review.check_uefa(calendar, []), 1)
            self.assertEqual(review.check_uefa(calendar, [], alert_public=True), 0)
            output.assert_not_called()


if __name__ == "__main__":
    unittest.main()
