class SegmentationBackend:
    name = "Base"

    def check_installation(self):
        return False, "Backend is not configured"

    def get_available_tasks(self):
        return []

    def run(self, volume_path, output_dir, task="aorta", callback=None):
        raise NotImplementedError

