import platform
import shutil
import sysconfig
from pathlib import Path

artifact_names = {
    "Linux": "libscope_compute.so",
    "Darwin": "libscope_compute.dylib",
    "Windows": "scope_compute.dll",
}
blood_artifact_names = {
    "Linux": "libscope_blood.so",
    "Darwin": "libscope_blood.dylib",
    "Windows": "scope_blood.dll",
}

system_name = platform.system()
artifact_name = artifact_names.get(system_name)
blood_artifact_name = blood_artifact_names.get(system_name)
if artifact_name is None or blood_artifact_name is None:
    raise SystemExit("Native Scope compute installation is not supported on this platform.")

project_root = Path(__file__).resolve().parents[1]
source = project_root / "rust" / "target" / "release" / artifact_name
if not source.is_file():
    raise SystemExit(f"Native extension artifact is missing: {source}")

extension_suffix = sysconfig.get_config_var("EXT_SUFFIX")
site_packages = sysconfig.get_paths().get("platlib")
if (
    not isinstance(extension_suffix, str)
    or not extension_suffix
    or not isinstance(site_packages, str)
):
    raise SystemExit("Python extension installation paths could not be resolved.")

destination = Path(site_packages) / f"scope_compute{extension_suffix}"
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source, destination)

blood_source = project_root / "blood" / blood_artifact_name
if blood_source.is_file():
    shutil.copy2(blood_source, Path(site_packages) / blood_artifact_name)
    print(f"Installed Blood specialist kernel: {blood_source.name}")
else:
    print("Blood specialist library was not found; Python fallback remains active.")
