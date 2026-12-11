# -*- coding: utf-8 -*-
"""投流线资源路径分派（2026-12-10 目录重排后的唯一入口）。

规则（火娃截图）：顶层按「带货内容设计-<方向>」分；方向内按**单个视频项目**分；
项目与视频不混在一个路径下。本模块把「片/版本 → 项目自持目录」的映射集中一处，
生产线各脚本一律从这里取路径，不再写死公共根。

目录约定（每个视频项目自持）:
  01-脚本与分镜/        形态A txt、形态B json、H3单元 json、分镜表、复盘文档
  02-提示词与提交存档/   每单元 prompt.txt + graph.json
  单元/                生成单元 mp4 ＋ asr/（wav+json）
  成片/                合成成片 mp4
  字幕/                .srt（设计时码）＋ _calibrated.srt（ASR 实测）
  验收/                _实测QC.json、_ASR校准.json、_sheet.jpg 宫格
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent          # _生产线/toufang
LINE = HERE.parent.parent                       # 带货内容设计-投流素材
VBD = LINE.parent                               # video-breakdown

ENGINE = LINE / "_引擎" / ".comfy"
ASSETS = LINE / "_公共资产"
SEL = LINE / "_筛选与排期"
REPORT = LINE / "_交付报告"
BENCH = LINE / "_对标素材"
KNOW = LINE / "_产品知识"
LIB = LINE / "_素材库" / "qianchuan"

FILM_DIR = {"P1": LINE / "P1-瞒着老公买的",
            "P2": LINE / "P2-它接得住",
            "P3": LINE / "P3-毛绒凭什么"}
VARIANT_DIR = {"P1A": "A版-首轮基线", "P1B": "B版-真实感"}


def project_dirs(key):
    """按片/版本返回该项目自持目录。P1A/P1B 同属 P1 项目下的两个版本目录。"""
    film = "P1" if key in VARIANT_DIR else key
    proj = FILM_DIR[film]
    sub = proj / VARIANT_DIR[key] if key in VARIANT_DIR else proj / "生成"
    return dict(proj=proj, base=sub,
                script=proj / "01-脚本与分镜",
                archive=sub / "02-提示词与提交存档",
                units=sub / "单元", asr=sub / "单元" / "asr",
                film=sub / "成片", srt=sub / "字幕", qc=sub / "验收")


def film_of(key):
    return "P1" if key in VARIANT_DIR else key
