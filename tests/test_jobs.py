"""Drive actual native builds in paths with spaces. No simulated child statuses."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


class Job:
    def __init__(self):
        parser = argparse.ArgumentParser()
        parser.add_argument("--alc", type=Path, required=True)
        parser.add_argument("--cxx", default="g++")
        args = parser.parse_args()
        self.alc, self.cxx = args.alc.resolve(), args.cxx
        self.temp = tempfile.TemporaryDirectory(prefix="al jobs ")
        self.path = Path(self.temp.name)

    def file(self, name, data):
        path = self.path / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def invoke(self, verdict, *args, data=b""):
        code = {"AC": 0, "OK": 0, "TOOL_ERROR": 2, "CANCELLED": 130}.get(verdict, 1)
        cmd = [self.alc, *args, "--json"]
        if "--cxx" not in args:
            cmd.extend(["--cxx", self.cxx])
        r = subprocess.run(cmd, input=data, capture_output=True, timeout=155, cwd=self.path)
        assert r.returncode == code, (cmd, code, r.returncode, r.stdout[:1000], r.stderr[:500])
        report = json.loads(r.stdout)
        assert report["verdict"] == verdict, (cmd, report)
        return report


def main(job):
    invoke = job.invoke
    src = ROOT / "examples/problem.al"
    exe = job.path / "stand alone.exe"
    cpp = job.path / "submitted.cpp"
    inp = job.file("sample.in", "3 1 2 -1\n")
    out = job.file("answer", b"  2\v\f\t\n")
    r = invoke("OK", "build", src, "-o", exe, "--export-cpp", cpp, "--opt")
    assert r["builds"] == 1 and r["compiler"] and cpp.is_file()
    with inp.open("rb") as stream:
        assert subprocess.check_output([exe], stdin=stream).split() == [b"2"]
    r = invoke("AC", "run", src, "--input", inp, "--expected", out, "--debug")
    assert r["time_ms"] == 2000 and r["memory_bytes"] == 512 << 20 and r["wall_us"] > 0
    r = invoke("WA", "run", exe, "--input", inp, "--expected", out, "--exact")
    assert r["builds"] == 0
    r = invoke("OK", "run", exe, data=inp.read_bytes())
    assert r["stdout"].split() == ["2"]
    invoke("RE", "run", exe, data=b"1 3")
    invoke("CE", "run", job.file("bad.al", "print bad"))
    invoke("CE", "build", job.file("bad.cpp", "#error oops"))
    invoke("TOOL_ERROR", "run", src, "--cxx", "no-such-cxx-123")
    for k in ("--time-ms", "--output-bytes", "--memory-mib"):
        invoke("TOOL_ERROR", "run", src, k, "0")
    before = inp.read_bytes()
    invoke("TOOL_ERROR", "run", src, "--input", inp, "--export-cpp", inp)
    assert inp.read_bytes() == before
    invoke("TOOL_ERROR", "build", src, "-o", src)
    child = job.file("child ;.cpp", """
#include <cstdio>
#include <thread>
#include <chrono>
#include <vector>
int main() {
    int c=getchar();
    if (c=='o') {for (int i=0;i<10000;++i) fputs("123456789", stderr); return 0;}
    if (c=='x') {putchar(0xff); putchar(0); return 0;}
    std::vector<char> mem(c=='m'?64*1024*1024:1,42);
    std::this_thread::sleep_for(std::chrono::seconds(2));
    return mem[0]-42;
}
""")
    invoke("OK", "build", child, "-o", exe)
    r = invoke("OLE", "run", exe, "--output-bytes", "47", data=b"o")
    assert len(r["stderr"]) <= 47
    invoke("TLE", "run", exe, "--time-ms", "60")
    invoke("MLE", "run", exe, "--memory-mib", "32", data=b"m")
    r = invoke("OK", "run", exe, data=b"x")
    assert r["stdout"] == "\ufffd\0"
    print("PASS: build, run, compiler failures, limits, token/exact comparison and JSON")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
