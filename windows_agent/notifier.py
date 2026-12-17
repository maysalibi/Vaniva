from __future__ import annotations
import subprocess
import sys

def notify_windows(title: str, message: str) -> tuple[bool, str]:
    """Show a Windows toast notification (best-effort, no extra deps).
    Falls back gracefully if toast API is unavailable.
    """
    if not sys.platform.startswith('win'):
        return False, 'Not Windows'
    def esc(s: str) -> str:
        return (s or '').replace("'", "''")
    t = esc(title)[:120]
    m = esc(message)[:240]
    ps = f'''
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$template = @"
<toast><visual><binding template=\"ToastGeneric\"><text>{t}</text><text>{m}</text></binding></visual></toast>
"@
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml($template)
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Vaniva').Show($toast)
'''
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return True, 'ok'
        return False, (r.stderr or r.stdout or 'toast failed').strip()[:300]
    except Exception as e:
        return False, str(e)
