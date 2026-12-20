import shutil
import subprocess
import sys
import importlib.util
from pathlib import Path
from .base import SegmentationBackend


class TotalSegmentatorBackend(SegmentationBackend):
    name = "TotalSegmentator"

    def check_installation(self, executable=""):
        if executable:
            return True, ("executable", executable)
        if importlib.util.find_spec("totalsegmentator"):
            return True, ("module", sys.executable)
        command = shutil.which("TotalSegmentator") or shutil.which("totalsegmentator")
        if command:
            return True, ("executable", command)
        return False, "TotalSegmentator is not installed. Install it with the panel button or configure AI executable."

    @staticmethod
    def _command(target, volume_path, output_dir, task):
        kind, executable = target
        worker = Path(__file__).with_name("worker.py")
        command = [sys.executable, "-u", str(worker), str(volume_path), str(output_dir), task]
        if kind == "executable":
            command.append(executable)
        return command

    def run(self, volume_path, output_dir, task="total", callback=None, executable=""):
        ok, target = self.check_installation(executable)
        if not ok:
            raise RuntimeError(target)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        command = self._command(target, volume_path, output_dir, task)
        return subprocess.run(command, check=True, capture_output=True, text=True)

    def start(self, volume_path, output_dir, task="total", executable=""):
        """Start inference without blocking Blender. Returns the Popen handle."""
        ok, target = self.check_installation(executable)
        if not ok:
            raise RuntimeError(target)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        log_path = output_dir / "totalsegmentator.log"
        command = self._command(target, volume_path, output_dir / "output", task)
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        return process, log_path

