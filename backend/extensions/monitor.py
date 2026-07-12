import psutil
import time


class Monitor:
    def __init__(self):
        self.data = {}

    def _format_bytes(self, b):
        """Convert bytes to a human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if b < 1024:
                return f"{b:.1f} {unit}"
            b /= 1024
        return f"{b:.1f} PB"

    def _format_duration(self, seconds):
        """Convert seconds to a human-readable duration."""
        if seconds < 60:
            return f"{int(seconds)}s"
        minutes, seconds = divmod(seconds, 60)
        if minutes < 60:
            return f"{int(minutes)}m {int(seconds)}s"
        hours, minutes = divmod(minutes, 60)
        if hours < 24:
            return f"{int(hours)}h {int(minutes)}m"
        days, hours = divmod(hours, 24)
        return f"{int(days)}d {int(hours)}h"

    def monitor(self):
        """Generate a complete health report in plain language."""
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk = psutil.disk_usage('/')
        net = psutil.net_io_counters()
        cpu_times = psutil.cpu_times()
        cpu_stats = psutil.cpu_stats()
        boot_time = psutil.boot_time()
        uptime = time.time() - boot_time
        temps = psutil.sensors_temperatures()
        fans = psutil.sensors_fans()
        battery = psutil.sensors_battery()
        connections = psutil.net_connections(kind='tcp')
        net_if_addrs = psutil.net_if_addrs()
        net_if_stats = psutil.net_if_stats()
        users = psutil.users()
        disk_io = psutil.disk_io_counters(perdisk=False)
        disk_partitions = psutil.disk_partitions()

        self.data = {
            "general": {
                "System Uptime": f"Running for {self._format_duration(uptime)}",
                "Last Reboot": time.ctime(boot_time),
                "CPU Cores": f"{psutil.cpu_count()} cores",
            },

            "cpu": {
                "Current Usage": f"{psutil.cpu_percent(interval=1)}%",
                "Time Spent on Applications": f"{cpu_times.user:.1f}s",
                "Time Spent on System Tasks": f"{cpu_times.system:.1f}s",
                "Time Spent Idle": f"{cpu_times.idle:.1f}s",
                "Process Switches": f"{cpu_stats.ctx_switches:,} times",
                "Hardware Interrupts": f"{cpu_stats.interrupts:,} times",
                "Software Interrupts": f"{cpu_stats.soft_interrupts:,} times",
            },

            "memory": {
                "Total RAM": self._format_bytes(mem.total),
                "Used RAM": self._format_bytes(mem.used),
                "Free RAM": self._format_bytes(mem.available),
                "RAM Usage": f"{mem.percent}%",
                "Swap Used": self._format_bytes(swap.used) if swap.used > 0 else "None",
            },

            "disk": {
                "Total Disk Space": self._format_bytes(disk.total),
                "Used Disk Space": self._format_bytes(disk.used),
                "Free Disk Space": self._format_bytes(disk.free),
                "Disk Usage": f"{disk.percent}%",
                "Data Read": self._format_bytes(disk_io.read_bytes),
                "Data Written": self._format_bytes(disk_io.write_bytes),
                "Read Operations": f"{disk_io.read_count:,}",
                "Write Operations": f"{disk_io.write_count:,}",
                "Partitions": [
                    {
                        "Device": p.device,
                        "Mount Point": p.mountpoint,
                        "File System": p.fstype,
                        "Options": p.opts
                    } for p in disk_partitions
                ]
            },

            "network": {
                "Data Received": self._format_bytes(net.bytes_recv),
                "Data Sent": self._format_bytes(net.bytes_sent),
                "Packets Received": f"{net.packets_recv:,}",
                "Packets Sent": f"{net.packets_sent:,}",
                "Active Connections": f"{len([c for c in connections if c.status == 'ESTABLISHED'])}",
                "Open Ports": f"{len([c for c in connections if c.status == 'LISTEN'])}",
                "Network Interfaces": {
                    iface: {
                        "Status": "Active" if stats.isup else "Inactive",
                        "Speed": f"{stats.speed} Mbps" if stats.speed > 0 else "Unknown",
                        "MAC Address": addrs[0].address if addrs else "Unknown"
                    }
                    for iface, stats in net_if_stats.items()
                    if (addrs := net_if_addrs.get(iface))
                }
            },

            "temperatures": {
                "CPU Temperature": f"{temps.get('coretemp', [('', 0)])[0][1]:.1f}°C",
                "SSD Temperature": f"{temps.get('nvme', [('', 0)])[0][1]:.1f}°C",
                "Fans": {
                    f"Fan {i}": f"{rpm} RPM" for i, rpm in enumerate(fans.get('fan', []))
                } if fans.get('fan') else "No fans detected",
                "Battery": {
                    "Percent": f"{battery.percent}%" if battery else "No battery detected",
                    "Charging": "Yes" if battery and battery.power_plugged else "No" if battery else "N/A"
                } if battery else "No battery detected"
            },

            "logged_in_users": {
                "Active Sessions": f"{len(users)}",
                "Details": [
                    f"{u.name} (from {u.host or 'local'})" for u in users
                ] if users else ["None"],
            }
        }

        return self.data
