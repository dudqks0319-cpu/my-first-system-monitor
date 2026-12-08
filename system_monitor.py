import rumps
import psutil

class SystemMonitorApp(rumps.App):
    def __init__(self):
        super(SystemMonitorApp, self).__init__("System Monitor")
        self._cpu_sample_ready = False
        self.timer = rumps.Timer(self.update_stats, 2)
        self.timer.start()

    def update_stats(self, _):
        cpu = psutil.cpu_percent(interval=None)
        if not self._cpu_sample_ready:
            self._cpu_sample_ready = True
            cpu = None
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        
        cpu_text = "—" if cpu is None else f"{cpu}%"
        stats_text = f"CPU: {cpu_text} | RAM: {memory}% | Disk: {disk}%"
        self.title = stats_text

if __name__ == "__main__":
    SystemMonitorApp().run()
