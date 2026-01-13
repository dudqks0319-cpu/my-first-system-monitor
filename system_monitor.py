import rumps
import psutil

class SystemMonitorApp(rumps.App):
    def __init__(self):
        super(SystemMonitorApp, self).__init__("System Monitor")
        self.timer = rumps.Timer(self.update_stats, 2)
        self.timer.start()

    def update_stats(self, _):
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        
        stats_text = f"CPU: {cpu}% | RAM: {memory}% | Disk: {disk}%"
        self.title = stats_text

if __name__ == "__main__":
    SystemMonitorApp().run()
