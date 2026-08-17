import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import matplotlib

matplotlib.use('Agg')

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection

from visualize import generate_timeline_chart


class TimelineChartTests(unittest.TestCase):
    def tearDown(self):
        plt.close('all')

    def test_uses_event_datetimes_and_exposure_bounds(self):
        exposure_start = datetime(2026, 6, 12, 21, 19, 20, tzinfo=timezone.utc)
        as_of = datetime(2026, 6, 14, 9, 0, tzinfo=timezone.utc)
        events = [
            {
                'EventTime': datetime(2026, 6, 13, 12, 30, tzinfo=timezone.utc),
                'EventName': 'GetObject',
            },
            {
                'EventTime': exposure_start,
                'EventName': 'PutBucketPolicy',
            },
        ]

        with tempfile.TemporaryDirectory() as directory, patch('visualize.plt.close'):
            output = Path(directory) / 'timeline.png'
            result = generate_timeline_chart(
                events,
                exposure_start,
                output,
                as_of_time=as_of,
            )
            ax = plt.gcf().axes[0]

            scatter = next(
                collection
                for collection in ax.collections
                if isinstance(collection, PathCollection)
            )
            plotted_times = sorted(scatter.get_offsets()[:, 0])
            expected_times = sorted(
                mdates.date2num(event['EventTime']) for event in events
            )
            self.assertEqual(len(plotted_times), 2)
            for plotted, expected in zip(plotted_times, expected_times):
                self.assertAlmostEqual(plotted, expected)

            exposure_line = next(
                line for line in ax.lines if line.get_label() == 'Exposure start'
            )
            self.assertAlmostEqual(
                mdates.date2num(exposure_line.get_xdata()[0]),
                mdates.date2num(exposure_start),
            )
            exposure_span = next(
                patch
                for patch in ax.patches
                if patch.get_label() == 'Exposure window'
            )
            self.assertAlmostEqual(
                exposure_span.get_x(),
                mdates.date2num(exposure_start),
            )
            self.assertAlmostEqual(
                exposure_span.get_x() + exposure_span.get_width(),
                mdates.date2num(as_of),
            )
            self.assertEqual(result, output)
            self.assertTrue(output.exists())
            self.assertGreater(output.stat().st_size, 1_000)

    def test_empty_and_single_event_charts_render(self):
        exposure_start = datetime(2026, 6, 12, 21, 19, 20, tzinfo=timezone.utc)
        as_of = datetime(2026, 6, 12, 22, 19, 20, tzinfo=timezone.utc)
        scenarios = {
            'empty': [],
            'single': [
                {
                    'EventTime': exposure_start,
                    'EventName': 'PutBucketPolicy',
                }
            ],
        }

        with tempfile.TemporaryDirectory() as directory:
            for name, events in scenarios.items():
                with self.subTest(name=name):
                    output = Path(directory) / f'{name}.png'
                    generate_timeline_chart(
                        events,
                        exposure_start,
                        output,
                        as_of_time=as_of,
                    )
                    self.assertTrue(output.exists())
                    self.assertGreater(output.stat().st_size, 1_000)


if __name__ == '__main__':
    unittest.main()
