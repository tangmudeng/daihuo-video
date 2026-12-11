# -*- coding: utf-8 -*-
"""下载 MoliData 返回的原片代理直链到 qianchuan/media/，供 breakdown.py 切镜+ASR 复用。
容错：3 次重试指数退避；失败写 failures 表不阻塞；已存在且非空则跳过。
用法: python fetch_media.py [--file samples/molidata_enrich_20261208.json]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from store import Store          # noqa: E402

MEDIA = BASE / "media"


def fetch(url, dest):
    for attempt in range(3):
        try:
            r = subprocess.run(
                ["curl", "-sS", "-L", "--max-time", "180", "-o", str(dest), url],
                capture_output=True, text=True)
            if r.returncode == 0 and dest.exists() and dest.stat().st_size > 10240:
                return True, dest.stat().st_size
            err = (r.stderr or "")[:200] or "文件过小/为空"
        except Exception as e:                       # noqa: BLE001
            err = str(e)[:200]
        time.sleep(2 ** (attempt + 1))
    return False, err


def main():
    f = BASE / "samples" / "molidata_enrich_20261208.json"
    if "--file" in sys.argv:
        f = Path(sys.argv[sys.argv.index("--file") + 1])
    recs = json.loads(f.read_text(encoding="utf-8"))
    MEDIA.mkdir(parents=True, exist_ok=True)
    st = Store()
    ok = 0
    for r in recs:
        url = r.get("video_proxy_url")
        key = r.get("dedup_key")
        if not url:
            continue
        iid = key.split(":")[-1]
        dest = MEDIA / ("%s.mp4" % iid)
        if dest.exists() and dest.stat().st_size > 10240:
            print("skip", dest.name, dest.stat().st_size)
            st.upsert({"dedup_key": key, "local_video": str(dest)})
            ok += 1
            continue
        good, info = fetch(url, dest)
        if good:
            print("ok  ", dest.name, info)
            st.upsert({"dedup_key": key, "local_video": str(dest)})
            ok += 1
        else:
            print("FAIL", dest.name, info)
            st.log_failure("fetch_media", key, "原片下载失败", info)
            if dest.exists():
                dest.unlink()
    st.rescore()
    st.close()
    print("下载完成 %d/%d -> %s" % (ok, len(recs), MEDIA))
    return 0


if __name__ == "__main__":
    sys.exit(main())
