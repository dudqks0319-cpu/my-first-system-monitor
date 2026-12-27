"""Local macOS menu bar monitor. No usage samples leave the process."""

from collections import deque
from datetime import datetime
from time import monotonic

import psutil
import rumps


def read_metric(read):
    try:
        return read()
    except (OSError, psutil.Error, NotImplementedError):
        return None


def percent(value):
    return "—" if value is None else f"{value:.0f}%"


def capacity(free, total):
    return f"여유 {free / 1e9:.1f} / 전체 {total / 1e9:.1f} GB"


class SystemMonitorApp(rumps.App):
    def __init__(self):
        super().__init__("System Monitor", title="맥 상태 · 준비 중", quit_button="종료")
        self.samples = deque(maxlen=120)
        self.ready = False
        self.compact = True
        self.paused = False
        self.interval = 2
        self.cpu_row = rumps.MenuItem("CPU · 측정 준비")
        self.trend_row = rumps.MenuItem("최근 CPU · 대기 중")
        self.memory_row = rumps.MenuItem("메모리 · 측정 준비")
        self.disk_row = rumps.MenuItem("시동 디스크 · 측정 준비")
        self.time_row = rumps.MenuItem("첫 측정 대기 중")
        self.mode = rumps.MenuItem("메뉴 막대에 CPU만 표시", callback=self.toggle_mode)
        self.mode.state = True
        self.pause = rumps.MenuItem("자동 갱신 일시 정지", callback=self.toggle_pause)
        self.fast = rumps.MenuItem("2초마다 갱신", callback=self.set_interval)
        self.slow = rumps.MenuItem("10초마다 갱신", callback=self.set_interval)
        self.fast.state = True
        self.menu = [
            self.cpu_row, self.trend_row, self.memory_row, self.disk_row, self.time_row,
            None, self.mode, self.fast, self.slow, self.pause,
            rumps.MenuItem("지금 확인", callback=self.update_stats),
        ]
        self.summary = "측정 준비"
        self.full_summary = "측정 준비"
        self.update_stats(None)
        self.timer = rumps.Timer(self.update_stats, self.interval)
        self.timer.start()

    def render_title(self):
        label = self.summary if self.compact else self.full_summary
        self.title = ("일시 정지 · " if self.paused else "") + label

    def toggle_mode(self, _):
        self.compact = not self.compact
        self.mode.state = self.compact
        self.render_title()

    def set_interval(self, sender):
        self.interval = 2 if sender is self.fast else 10
        self.fast.state = self.interval == 2
        self.slow.state = self.interval == 10
        self.timer.stop()
        self.timer = rumps.Timer(self.update_stats, self.interval)
        if not self.paused:
            self.timer.start()

    def toggle_pause(self, _):
        self.paused = not self.paused
        if self.paused:
            self.timer.stop()
            self.pause.title = "자동 갱신 다시 시작"
        else:
            self.pause.title = "자동 갱신 일시 정지"
            self.ready = False
            self.samples.clear()
            self.update_stats(None)
            self.timer.start()
        self.render_title()

    def update_stats(self, _):
        # cpu_percent needs a baseline. Never present its first 0 as a reading.
        value = read_metric(lambda: psutil.cpu_percent(interval=None))
        cpu = value if self.ready else None
        self.ready = value is not None
        memory = read_metric(psutil.virtual_memory)
        disk = read_metric(lambda: psutil.disk_usage("/"))
        now = monotonic()
        if cpu is not None:
            self.samples.append((now, cpu))
        while self.samples and now - self.samples[0][0] > 60:
            self.samples.popleft()

        cpu_text = "준비 중" if self.ready and cpu is None else percent(cpu)
        memory_text = percent(memory.percent if memory else None)
        disk_text = percent(disk.percent if disk else None)
        self.summary = f"CPU {cpu_text}"
        self.full_summary = f"{self.summary} · RAM {memory_text} · 디스크 {disk_text}"
        self.cpu_row.title = f"CPU 사용률 · {cpu_text}" if self.ready else "CPU · 측정 불가"
        if self.samples:
            values = [v for _, v in self.samples]
            self.trend_row.title = (
                f"최근 1분 표본 {len(values)}개 · 평균 {percent(sum(values) / len(values))}"
                f" · 최고 {percent(max(values))}"
            )
        else:
            self.trend_row.title = "최근 CPU · 대기 중"
        self.memory_row.title = (
            f"메모리 {memory_text} · {capacity(memory.available, memory.total)}"
            if memory else "메모리 · 측정 불가"
        )
        self.disk_row.title = (
            f"시동 디스크 {disk_text} · {capacity(disk.free, disk.total)}"
            if disk else "시동 디스크 · 측정 불가"
        )
        stamp = datetime.now().strftime("%H:%M:%S")
        if not self.ready and not memory and not disk:
            self.time_row.title = f"{stamp} · 측정 실패, 다시 확인해 주세요"
        else:
            self.time_row.title = f"최근 확인 · {stamp}"
        self.render_title()


if __name__ == "__main__":
    SystemMonitorApp().run()
