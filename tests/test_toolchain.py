"""Exercise discovery without modifying PATH, the supplied compiler or any installation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def link_or_copy(src, dst):
    # The output-collision test below targets this name. Keep it independent
    # even if the implementation being tested has a regression.
    if Path(src).name == "clang++.exe":
        return shutil.copy2(src, dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def staged_copy(bundle, target):
    """Link files to save space. Never modify a linked file in place."""
    for name in ("include", "lib", "x86_64-w64-mingw32", "bin"):
        shutil.copytree(bundle / name, target / name, copy_function=link_or_copy)


def test(args, root):
    windows = os.name == "nt"
    suffix = ".exe" if windows else ""
    home = root / "ez 설치 Ω"
    cwd = root / "내 문제"
    temp = root / "임시 폴더"
    for directory in (home, cwd, temp):
        directory.mkdir()
    engine = home / ("ezc" + suffix)
    shutil.copy2(args.ezc, engine)

    def invoke(expected, *params, env=None, data=b""):
        p = subprocess.run([engine, *params, "--json"], cwd=cwd, env=env, input=data,
                           capture_output=True, timeout=180)
        assert p.returncode == expected, (params, p.returncode, p.stdout[:1800], p.stderr[:500])
        return json.loads(p.stdout)

    def doctor(source, *params, env=None, success=True):
        report = invoke(0 if success else 2, "doctor", *params, env=env)
        assert report["source"] == source and report["ok"] is success, report
        assert report["message"] and report["checks"]["run"] is success, report
        if success:
            assert report["version"] and Path(report["path"]).is_absolute(), report
            assert all(report["checks"][name] for name in ("version", "cpp20", "int128")), report
        return report

    source = cwd / "풀이 Ω.ez"
    source.write_text("read n: int\nread a: int[n]\nprint sum(a)\n", encoding="utf-8")
    sample = b"5\n1 2 3 4 5\n"
    isolated = {k: v for k, v in os.environ.items() if k.upper() in
                {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT"}}
    isolated.update(PATH="", TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    if windows:
        system = Path(os.environ["SystemRoot"])
        isolated["PATH"] = os.pathsep.join(map(str, (system / "System32", system)))

    # No compiler is required for standalone ez source analysis.
    subprocess.run([engine, "check", source], check=True, cwd=cwd, env=isolated, timeout=20)
    absent = doctor("none", env=isolated, success=False)
    assert "--cxx" in absent["message"], absent
    assert invoke(2, "build", source, env=isolated)["verdict"] == "TOOL_ERROR"
    fake = cwd / "bin"
    fake.mkdir()
    for basename in ("g++", "clang++"):
        for directory in (cwd, fake):
            shutil.copy2(engine, directory / (basename + suffix))
    trap = dict(isolated, PATH=os.pathsep.join((".", "bin", str(cwd), str(fake), isolated["PATH"])))
    doctor("none", env=trap, success=False)
    bundled = cwd / "toolchain" / "bin"
    bundled.mkdir(parents=True)
    shutil.copy2(engine, bundled / ("clang++" + suffix))
    doctor("none", env=trap, success=False)
    doctor("explicit", "--cxx", "missing-compiler-for-ez", success=False)
    # A successful --version is insufficient evidence of a working compiler.
    fake_result = doctor("explicit", "--cxx", engine, env=isolated, success=False)
    assert fake_result["checks"]["version"] and not fake_result["checks"]["cpp20"], fake_result
    assert invoke(2, "doctor", "--json")["ok"] is False
    if args.cxx:
        explicit = doctor("explicit", "--cxx", args.cxx)
        assert not Path(explicit["path"]).is_relative_to(cwd)
        if shutil.which("g++") or shutil.which("clang++"):
            automatic = doctor("system")
            assert not Path(automatic["path"]).is_relative_to(cwd)
    print("PASS discovery, explicit selection, missing compiler, feature check, project exclusion")
    if not windows:
        return
    marker = home / "toolchain.version"
    marker.write_bytes(b"llvm-mingw-20261215-ucrt-x86_64\n")
    missing = doctor("bundled", success=False)
    assert "clang++.exe" in missing["message"] and "Full" in missing["message"], missing
    if args.cxx:
        doctor("explicit", "--cxx", args.cxx)
    if not args.bundle:
        print("SKIP complete Windows bundle (provide --bundle)")
        return

    location = home / "toolchain"
    staged_copy(args.bundle, location)
    compiler = location / "bin" / "clang++.exe"
    dll = location / "bin" / "libclang-cpp.dll"
    dll.rename(dll.with_suffix(".absent"))
    missing = doctor("bundled", success=False)
    assert "libclang-cpp.dll" in missing["message"], missing
    dll.with_suffix(".absent").rename(dll)
    doctor("explicit", "--cxx", "missing-compiler-for-ez", env=isolated, success=False)
    bundled = doctor("bundled", env=isolated)
    assert Path(bundled["path"]).samefile(compiler) and bundled["path"] == bundled["bundled_path"]
    doctor("explicit", "--cxx", compiler, env=isolated)
    assert invoke(2, "build", source, "-o", compiler, env=isolated)["builds"] == 0
    executable = cwd / "단독 실행.exe"
    report = invoke(0, "build", source, "-o", executable, "--release", env=trap)
    assert Path(report["command"][0]).samefile(compiler) and "-static" in report["command"], report
    assert "-std=c++20" in report["command"] and report["builds"] == 1
    cpp = cwd / "내 풀이.cpp"
    (cwd / "value.hpp").write_bytes(b"constexpr int value = 15;\n")
    cpp.write_bytes(b'#include "value.hpp"\n#include <iostream>\nint main(){std::cout << value;}\n')
    subprocess.run([engine, "check", cpp], check=True, cwd=cwd, env=isolated, timeout=150)
    result = invoke(0, "run", cpp, "--debug", env=isolated)
    assert result["stdout"] == "15" and "-static" in result["command"], result
    # Hide the bundle after linking. This also exercises 'run prebuilt' without a compiler.
    location.rename(home / "offline")
    standalone = subprocess.run([executable], input=sample, capture_output=True, env=isolated,
                                cwd=temp, check=True, timeout=20)
    assert standalone.stdout.split() == [b"15"], standalone
    prebuilt = invoke(0, "run", executable, env=isolated, data=sample)
    assert prebuilt["stdout"].split() == ["15"] and not prebuilt["builds"], prebuilt
    assert not list(temp.glob("ezc-*")), list(temp.iterdir())
    print("PASS Windows Full repair, stripped PATH, Unicode, C++20, ez and standalone binary")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", help="optional system compiler for explicit selection and fallback tests")
    parser.add_argument("--bundle", type=Path, help="Windows toolchain directory containing bin/clang++.exe")
    args = parser.parse_args()
    if args.cxx and Path(args.cxx).parent != Path("."):
        args.cxx = str(Path(args.cxx).resolve())
    with tempfile.TemporaryDirectory(prefix="ez doctor ") as directory:
        test(args, Path(directory))
