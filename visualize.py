from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt


EXPOSURE_EVENT_NAMES = {'PutBucketPolicy', 'PutBucketAcl'}


def _as_utc(value):
    """Return a datetime normalized to UTC, accepting ISO timestamps."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if not isinstance(value, datetime):
        raise TypeError(f'Expected a datetime or ISO timestamp, got {type(value).__name__}')
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def generate_timeline_chart(
    events,
    exposure_time,
    output_file='timeline.png',
    as_of_time=None,
):
    """Generate a chronological event timeline and highlighted exposure window."""
    exposure_time = _as_utc(exposure_time)
    as_of_time = _as_utc(as_of_time or datetime.now(timezone.utc))
    if as_of_time < exposure_time:
        raise ValueError('as_of_time cannot be earlier than exposure_time')

    timeline_events = sorted(
        (
            (_as_utc(event['EventTime']), event.get('EventName', 'Unknown event'))
            for event in (events or [])
            if event.get('EventTime') is not None
        ),
        key=lambda item: item[0],
    )

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.axhline(0, color='#64748b', linewidth=1, zorder=1)
    ax.axvspan(
        exposure_time,
        as_of_time,
        color='#ef4444',
        alpha=0.14,
        label='Exposure window',
        zorder=0,
    )
    ax.axvline(
        exposure_time,
        color='#b91c1c',
        linewidth=2,
        linestyle='--',
        label='Exposure start',
        zorder=3,
    )

    if timeline_events:
        times, names = zip(*timeline_events)
        colors = [
            '#dc2626' if name in EXPOSURE_EVENT_NAMES else '#2563eb'
            for name in names
        ]
        ax.scatter(times, [0] * len(times), c=colors, s=70, zorder=4)
        for index, (event_time, name) in enumerate(timeline_events):
            offset = 18 if index % 2 == 0 else -28
            ax.annotate(
                name,
                (event_time, 0),
                xytext=(0, offset),
                textcoords='offset points',
                ha='center',
                va='bottom' if offset > 0 else 'top',
                fontsize=8,
                rotation=25,
            )
    else:
        ax.text(
            0.5,
            0.62,
            'No CloudTrail events in this report',
            transform=ax.transAxes,
            ha='center',
            color='#475569',
        )

    all_times = [time for time, _ in timeline_events] + [exposure_time, as_of_time]
    start, end = min(all_times), max(all_times)
    span = end - start
    padding = span * 0.05 if span.total_seconds() else None
    if padding is None:
        padding = timedelta(hours=1)
    ax.set_xlim(start - padding, end + padding)
    ax.set_ylim(-0.55, 0.55)
    ax.set_yticks([])
    ax.set_xlabel('Event time (UTC)')
    ax.set_title('BreachClock - Exposure Timeline', fontsize=12, fontweight='bold')
    locator = mdates.AutoDateLocator(minticks=3, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.legend(loc='upper left', frameon=False)
    ax.grid(axis='x', color='#cbd5e1', alpha=0.5, linewidth=0.7)

    fig.tight_layout()
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"[+] Chart saved to {output_path}")
    return output_path
