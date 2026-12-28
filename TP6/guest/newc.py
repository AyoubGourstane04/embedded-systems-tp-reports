"""Create the minimal gzip-compressed initramfs for the disposable guest."""
from pathlib import Path
import gzip
import stat
import sys

busybox, init, built, output = map(Path, sys.argv[1:5])
release = sys.argv[5]
archive = bytearray()
names = ["awk","cat","chmod","cmp","dd","dmesg","grep","insmod","ls","lsmod","mknod",
         "modinfo","mount","nproc","poweroff","rm","rmmod","sh","sleep","tail","tee","uname","wc"]
index = 0

def append(name,mode,data=b"",major=0,minor=0):
    global index
    index += 1
    filename=name.encode()+b"\0"
    fields=[index,mode,0,0,1,0,len(data),0,0,major,minor,len(filename),0]
    archive.extend(b"070701"+b"".join(f"{value:08x}".encode() for value in fields))
    archive.extend(filename)
    archive.extend(b"\0"*((-len(archive)) % 4))
    archive.extend(data)
    archive.extend(b"\0"*((-len(archive)) % 4))

for directory in ("bin","sbin","dev","proc","sys","tmp","lib","lib/modules",f"lib/modules/{release}"):
    append(directory,stat.S_IFDIR|0o755)
append("dev/console",stat.S_IFCHR|0o600,major=5,minor=1)
append("dev/null",stat.S_IFCHR|0o666,major=1,minor=3)
append("bin/busybox",stat.S_IFREG|0o755,busybox.read_bytes())
for name in names:
    append("bin/"+name,stat.S_IFLNK|0o777,b"busybox")
append("init",stat.S_IFREG|0o755,init.read_bytes())
for name in ("hello.ko","tpbuf.ko","test_tpbuf"):
    append(name,stat.S_IFREG|0o755,(built/name).read_bytes())
for name in ("hello.ko","tpbuf.ko"):
    append(f"lib/modules/{release}/{name}",stat.S_IFLNK|0o777,("/"+name).encode())
append(f"lib/modules/{release}/modules.dep",stat.S_IFREG|0o644,b"hello.ko:\ntpbuf.ko:\n")
append("TRAILER!!!",0)
with output.open("wb") as stream:
    with gzip.GzipFile(fileobj=stream,mode="wb",mtime=0) as compressed:
        compressed.write(archive)
