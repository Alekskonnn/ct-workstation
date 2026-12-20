"""Read recent worker output into stage progress and a stage ETA."""

import re
import time


_STAGES = (
    ("preparing aorta-centered renal artery crop", "Preparing the renal artery model crop"),
    ("renal/visceral artery crop uses", "Building a branch-aware inference crop"),
    ("predicting celiac, sma, and renal arteries", "Predicting renal and visceral arteries"),
    ("renal artery task complete", "Saving renal and visceral artery masks"),
    ("gpu memory was insufficient; retrying branch segmentation on cpu", "Retrying branch model on CPU"),
    ("generating rough segmentation", "Locating the aorta and iliacs"),
    ("predicting part", "Predicting aorta and common iliacs"),
    ("resampling...", "Resampling the CT or masks"),
    ("saving segmentations", "Saving aorta and iliac masks"),
    ("downloading the skeleton recall abdominal artery model", "Downloading the higher-recall branch model"),
    ("using the topology-aware skeleton recall vessel model", "Using the higher-recall branch model"),
    ("skeleton recall checkpoint unavailable", "Using the standard branch model"),
    ("preparing abdominal branch model", "Preparing abdominal branch model"),
    ("segmenting the abdominal arterial tree on", "Predicting abdominal branches with higher recall"),
    ("saving the abdominal branch mask", "Saving the abdominal branch mask"),
)
_TQDM = re.compile(r"(\d+)%\|.*?\[[^\]<]*(?:<([^,\]]+))?")
_DOWNLOAD = re.compile(r"^CT_PROGRESS (\d+) (\d+) (\d+)$")


def _parse_duration(value):
    if not value:
        return None
    fields = value.split(":")
    if not all(field.isdecimal() for field in fields):
        return None
    seconds = 0
    for field in fields:
        seconds = seconds * 60 + int(field)
    return seconds


class WorkerProgress:
    def __init__(self, log_path, previous=None):
        self.log_path = log_path
        self.offset = 0
        self.partial = b""
        self.stage = "Starting aorta and iliac segmentation"
        self.fraction = -1.0
        self.estimated_end = None
        self.started = time.monotonic()
        self.previous = previous
        self.device = ""
        self.downloaded = False

    def _set_stage(self, stage):
        if stage != self.stage:
            self.stage = stage
            self.fraction = -1.0
            self.estimated_end = None

    def _set_progress(self, fraction, seconds):
        self.fraction = min(1.0, max(0.0, fraction))
        self.estimated_end = time.monotonic() + seconds if seconds is not None else None

    def _feed(self, line):
        lower = line.lower()
        if line.startswith("CT_DEVICE "):
            self.device = line.removeprefix("CT_DEVICE ")
            return
        if "downloading model for task " in lower:
            self.downloaded = True
            self._set_stage("Downloading TotalSegmentator weights")
        elif lower.startswith("predicted in") or lower.startswith("resampled in"):
            if self.fraction >= 1.0:
                self._set_stage("Preparing the next inference step")
        else:
            for marker, stage in _STAGES:
                if marker in lower:
                    if marker.startswith("downloading"):
                        self.downloaded = True
                    self._set_stage(stage)
                    break
        match = _DOWNLOAD.match(line)
        if match:
            done, total, seconds = map(int, match.groups())
            if total:
                self._set_progress(done / total, seconds)
            return
        match = _TQDM.search(line)
        if match:
            self._set_progress(int(match[1]) / 100, _parse_duration(match[2]))

    def read(self):
        try:
            with self.log_path.open("rb") as log:
                log.seek(self.offset)
                chunk = log.read(128 * 1024)
                self.offset = log.tell()
        except OSError:
            return
        if chunk:
            lines = re.split(rb"[\r\n]", self.partial + chunk)
            self.partial = lines.pop()[-4096:]
            if self.partial.endswith(b"]"):
                # tqdm writes carriage returns before its current update.
                lines.append(self.partial)
                self.partial = b""
            for line in lines:
                self._feed(line.decode("utf-8", errors="replace").strip())

    def eta_text(self):
        if self.fraction >= 1.0:
            return "Finishing stage…"
        if self.estimated_end is None:
            return "Estimating stage time…"
        remaining = max(0, round(self.estimated_end - time.monotonic()))
        if not remaining:
            return "Finishing stage…" if self.fraction >= 1.0 else "Updating stage estimate…"
        minutes, seconds = divmod(remaining, 60)
        return f"Stage ETA about {minutes}m {seconds:02d}s" if minutes else f"Stage ETA about {seconds}s"

    def run_eta_text(self):
        if self.downloaded or not self.previous or self.previous.get("device") != self.device:
            return ""
        remaining = round(self.previous["seconds"] - self.elapsed())
        if remaining <= 0:
            return ""
        minutes, seconds = divmod(remaining, 60)
        return f"Run ETA about {minutes}m {seconds:02d}s (prior run)"

    def elapsed(self):
        return time.monotonic() - self.started
