import platform
import psutil
import subprocess
import re
import json
import sys

# just a helper to collect system info
def get_system_specs():

    print("\n--- Collecting System Specs ---")

    # OS Info
    os_info = {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version()
    }
    print(f"[OS] {os_info['system']} {os_info['release']}")

    # CPU Info
    cpu_freq = psutil.cpu_freq()
    cpu_info = {
        "name": platform.processor(),
        "physical_cores": psutil.cpu_count(logical=False),
        "total_cores": psutil.cpu_count(logical=True),
        "frequency_mhz": cpu_freq.max if cpu_freq else 0
    }

    print(f"[CPU] Model: {cpu_info['name']}")
    print(f"[CPU] Cores: {cpu_info['physical_cores']} Physical / {cpu_info['total_cores']} Total")
    print(f"[CPU] Max Clock: {cpu_info['frequency_mhz']} MHz")

    # RAM Info
    memory = psutil.virtual_memory()
    ram_info = {"total_gb": round(memory.total / (1024**3), 2)}
    print(f"[RAM] Installed: {ram_info['total_gb']} GB")

    # Storage (C: on Windows, / on Linux/Mac)
    disk_root = "C:\\" if platform.system() == "Windows" else "/"
    disk_use = psutil.disk_usage(disk_root)

    storage_info = {
        "total_gb": round(disk_use.total / (1024**3), 2),
        "free_gb": round(disk_use.free / (1024**3), 2)
    }

    print(f"[Storage] Total: {storage_info['total_gb']} GB")
    print(f"[Storage] Free: {storage_info['free_gb']} GB")

    # GPU Info (varies by OS)
    gpu_info = {"name": "N/A", "vram_gb": 0}

    try:
        if platform.system() == "Windows":
            cmd = 'powershell "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM | Format-List"'
            out = subprocess.check_output(cmd, text=True, shell=True, stderr=subprocess.DEVNULL)
            name_match = re.search(r"Name\s+:\s+(.+)", out)
            ram_match = re.search(r"AdapterRAM\s+:\s+(\d+)", out)

            if name_match:
                gpu_info["name"] = name_match.group(1).strip()

            if ram_match:
                gpu_info["vram_gb"] = round(int(ram_match.group(1)) / (1024**3), 2)

        elif platform.system() == "Linux":
            cmd = "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
            out = subprocess.check_output(cmd, text=True, shell=True, stderr=subprocess.DEVNULL).strip()
            name, mem = out.split(",")
            gpu_info["name"] = name.strip()
            gpu_info["vram_gb"] = round(int(mem.strip().split()[0]) / 1024, 2)

        elif platform.system() == "Darwin":
            cmd = "system_profiler SPDisplaysDataType | grep -E 'Chipset Model|VRAM'"
            out = subprocess.check_output(cmd, text=True, shell=True, stderr=subprocess.DEVNULL)
            nm = re.search(r"Chipset Model:\s*(.*)", out)
            vr = re.search(r"VRAM \(Total\):\s*(\d+)\s*(MB|GB)", out)

            if nm:
                gpu_info["name"] = nm.group(1).strip()

            if vr:
                val, unit = vr.groups()
                val = int(val)
                gpu_info["vram_gb"] = round(val / 1024, 2) if unit == "MB" else val

    except Exception as e:
        print(f"[GPU] Unable to read GPU info ({e})")

    print(f"[GPU] Name: {gpu_info['name']}")
    print(f"[GPU] VRAM: {gpu_info['vram_gb']} GB")

    return {
        "os": os_info,
        "cpu": cpu_info,
        "ram": ram_info,
        "storage": storage_info,
        "gpu": gpu_info
    }


# creates a small database file if missing
def create_requirements_db():
    file_name = "requirements.json"
    try:
        import os
        if not os.path.exists(file_name):
            print("Creating requirements.json...")
            data = {
                "Cyberpunk 2077 (Minimum)": {
                    "min_ram_gb": 8,
                    "min_cpu_cores": 4,
                    "min_gpu_vram_gb": 3,
                    "min_storage_gb": 70
                },
                "Elden Ring (Minimum)": {
                    "min_ram_gb": 12,
                    "min_cpu_cores": 6,
                    "min_gpu_vram_gb": 3,
                    "min_storage_gb": 60
                },
                "VS Code (Recommended)": {
                    "min_ram_gb": 1,
                    "min_cpu_cores": 2,
                    "min_gpu_vram_gb": 0,
                    "min_storage_gb": 1
                }
            }
            with open(file_name, "w") as f:
                json.dump(data, f, indent=2)
    except:
        print("Could not create requirements.json!")


def check_requirements(my_specs, reqs):

    print("\n--- Compatibility Check ---\n")

    my_ram = my_specs["ram"]["total_gb"]
    my_cpu = my_specs["cpu"]["physical_cores"]
    my_gpu = my_specs["gpu"]["vram_gb"]
    my_free = my_specs["storage"]["free_gb"]

    ok_ram = my_ram >= reqs["min_ram_gb"]
    ok_cpu = my_cpu >= reqs["min_cpu_cores"]
    ok_gpu = my_gpu >= reqs["min_gpu_vram_gb"]
    ok_store = my_free >= reqs["min_storage_gb"]

    print(f"[RAM] Need {reqs['min_ram_gb']} GB | You: {my_ram} GB    [{'PASS' if ok_ram else 'FAIL'}]")
    print(f"[CPU] Need {reqs['min_cpu_cores']} Cores | You: {my_cpu}    [{'PASS' if ok_cpu else 'FAIL'}]")
    print(f"[GPU] Need {reqs['min_gpu_vram_gb']} GB VRAM | You: {my_gpu}    [{'PASS' if ok_gpu else 'FAIL'}]")
    print(f"[Storage] Need {reqs['min_storage_gb']} GB | You: {my_free} GB    [{'PASS' if ok_store else 'FAIL'}]")

    if ok_ram and ok_cpu and ok_gpu and ok_store:
        print("\n✔ Your system meets the minimum requirements!")
    else:
        print("\n✖ Your system does NOT meet the requirements.")


def main():
    create_requirements_db()

    try:
        with open("requirements.json", "r") as f:
            db = json.load(f)
    except:
        print("Failed to read requirements.json")
        return

    print("Choose software to check:\n")
    keys = list(db.keys())

    for i, k in enumerate(keys):
        print(f"{i+1}) {k}")

    try:
        choice = int(input("\nEnter choice: ")) - 1
        if not (0 <= choice < len(keys)):
            raise ValueError()
    except:
        print("Invalid input.")
        return

    selected = keys[choice]
    reqs = db[selected]

    print(f"\nChecking for: {selected}\n")

    specs = get_system_specs()
    check_requirements(specs, reqs)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        create_requirements_db()
        with open("requirements.json") as f:
            r = json.load(f)["VS Code (Recommended)"]
        check_requirements(get_system_specs(), r)
    else:
        main()
