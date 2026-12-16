import unittest
from datetime import date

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


if __name__ == "__main__":
    unittest.main()
