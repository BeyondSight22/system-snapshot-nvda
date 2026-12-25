# System Snapshot
import ctypes, re, subprocess, time
import api, globalPluginHandler, scriptHandler, ui

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_=[("dwLength",ctypes.c_ulong),("dwMemoryLoad",ctypes.c_ulong),("ullTotalPhys",ctypes.c_ulonglong),("ullAvailPhys",ctypes.c_ulonglong),("ullTotalPageFile",ctypes.c_ulonglong),("ullAvailPageFile",ctypes.c_ulonglong),("ullTotalVirtual",ctypes.c_ulonglong),("ullAvailVirtual",ctypes.c_ulonglong),("ullAvailExtendedVirtual",ctypes.c_ulonglong)]

class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_=[("ACLineStatus",ctypes.c_ubyte),("BatteryFlag",ctypes.c_ubyte),("BatteryLifePercent",ctypes.c_ubyte),("SystemStatusFlag",ctypes.c_ubyte),("BatteryLifeTime",ctypes.c_ulong),("BatteryFullLifeTime",ctypes.c_ulong)]

def _gb(n): return n/(1024**3)

def _cpu():
    def t():
        i=ctypes.c_ulonglong(); k=ctypes.c_ulonglong(); u=ctypes.c_ulonglong()
        return (i.value,k.value,u.value) if ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i),ctypes.byref(k),ctypes.byref(u)) else None
    a=t()
    if a is None: return None
    time.sleep(0.3); b=t()
    if b is None: return None
    total=(b[1]-a[1])+(b[2]-a[2])
    return max(0,min(100,round(100*(1-(b[0]-a[0])/total)))) if total>0 else 0

def _mem():
    s=MEMORYSTATUSEX(); s.dwLength=ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)): return None
    return s.ullTotalPhys-s.ullAvailPhys, s.ullTotalPhys, s.dwMemoryLoad

def _disk():
    f=ctypes.c_ulonglong(); t=ctypes.c_ulonglong()
    return (f.value,t.value) if ctypes.windll.kernel32.GetDiskFreeSpaceExW("C:\\",ctypes.byref(f),ctypes.byref(t),None) else None

def _batt():
    s=SYSTEM_POWER_STATUS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)): return None
    if s.BatteryFlag==128 or s.BatteryLifePercent==255: return "No battery"
    text="Battery %d percent, %s"%(s.BatteryLifePercent,"plugged in" if s.ACLineStatus==1 else "on battery")
    if s.ACLineStatus!=1 and s.BatteryLifeTime!=0xFFFFFFFF:
        text+=", about %d hours %d minutes left"%(s.BatteryLifeTime//3600,(s.BatteryLifeTime%3600)//60)
    return text

def _wifi():
    try:
        out=subprocess.run(["netsh","wlan","show","interfaces"],capture_output=True,text=True,timeout=5,creationflags=0x08000000)
    except Exception:
        return "Wi-Fi unavailable"
    ssid=re.search(r"^\s*SSID\s*:\s*(.+)$",out.stdout,re.M)
    sig=re.search(r"^\s*Signal\s*:\s*(\d+%)",out.stdout,re.M)
    if not ssid or not ssid.group(1).strip(): return "Wi-Fi not connected"
    return "Wi-Fi %s%s"%(ssid.group(1).strip(),", signal "+sig.group(1) if sig else "")

def _up():
    mins=ctypes.windll.kernel32.GetTickCount64()//60000
    d,r=divmod(mins,1440); h,m=divmod(r,60)
    return ("Up %d days, %d hours, %d minutes"%(d,h,m)) if d else ("Up %d hours, %d minutes"%(h,m))

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    __gestures={"kb:NVDA+alt+r":"summary","kb:NVDA+alt+c":"cpu","kb:NVDA+alt+m":"memory","kb:NVDA+alt+d":"disk","kb:NVDA+alt+y":"battery","kb:NVDA+alt+w":"wifi","kb:NVDA+alt+u":"uptime","kb:NVDA+alt+h":"help"}
    def _say(self,text):
        if scriptHandler.getLastScriptRepeatCount()>0:
            api.copyToClip(text); ui.message("Copied. "+text)
        else:
            ui.message(text)
    def script_summary(self,gesture):
        p=[]; c=_cpu()
        if c is not None: p.append("CPU %d percent"%c)
        m=_mem()
        if m: p.append("memory %d percent"%m[2])
        b=_batt()
        if b: p.append(b[0].lower()+b[1:])
        self._say(", ".join(p) if p else "System information unavailable")
    script_summary.__doc__="Announce CPU, memory, and battery summary"
    def script_cpu(self,gesture):
        c=_cpu(); self._say("CPU %d percent"%c if c is not None else "CPU unavailable")
    script_cpu.__doc__="Announce CPU load"
    def script_memory(self,gesture):
        m=_mem(); self._say("Memory %.1f of %.1f gigabytes, %d percent"%(_gb(m[0]),_gb(m[1]),m[2]) if m else "Memory unavailable")
    script_memory.__doc__="Announce memory used and total"
    def script_disk(self,gesture):
        d=_disk(); self._say("Disk C, %.0f gigabytes free of %.0f"%(_gb(d[0]),_gb(d[1])) if d else "Disk unavailable")
    script_disk.__doc__="Announce disk C free space"
    def script_battery(self,gesture): self._say(_batt() or "Battery unavailable")
    script_battery.__doc__="Announce battery level"
    def script_wifi(self,gesture): self._say(_wifi())
    script_wifi.__doc__="Announce Wi-Fi name and signal"
    def script_uptime(self,gesture): self._say(_up())
    script_uptime.__doc__="Announce system uptime"
    def script_help(self,gesture): ui.message("System Snapshot. NVDA Alt R summary, C CPU, M memory, D disk, Y battery, W Wi-Fi, U uptime. Press a key twice to copy.")
    script_help.__doc__="Announce System Snapshot keys"
