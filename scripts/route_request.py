#!/usr/bin/env python3
"""Route a diagram request to the smallest reliable lvsea-draw workflow."""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any


ROUTES: dict[str, dict[str, Any]] = {
    "codebase-knowledge-graph": {
        "executor": "understand",
        "patterns": [
            (r"知识图谱|代码.*(理解|关系|依赖)|理解.*(仓库|代码库|项目)|变更影响|入职导览|业务域|代码库", 5),
            (r"github\.com|repo|repository|仓库|monorepo", 1),
        ],
        "outputs": ["knowledge-graph.json", "interactive dashboard", "analysis notes"],
        "validation": ["graph directory and graph commit freshness", "project-scoped git diff"],
        "fallback": ["evidence-architecture", "technical-explainer-illustrator"],
    },
    "editable-drawio": {
        "executor": "drawio-skill",
        "patterns": [
            (r"draw\.?io|\.drawio|drawio-skill|agents365|xml|云厂商图标|实时.*(编辑|预览)", 6),
            (r"可编辑|继续修改|导出.*(png|svg)", 1),
        ],
        "outputs": [".drawio or XML source", "optional PNG/SVG"],
        "validation": [
            "XML parse and cell/edge reference checks",
            "draw.io CLI/version probe when import or export is requested",
            "self-check or PNG visual readback when the provider supports it",
        ],
        "fallback": ["bruce-drawio", "precise-technical-graphic", "evidence-architecture"],
        "provider_policy": "Prefer the installed drawio-skill; use bruce-drawio or Draw.io MCP only when actually detected.",
    },
    "whiteboard-workbench": {
        "executor": "drawnix",
        "patterns": [
            (r"白板|思维导图|自由画|草图|先.*(讨论|梳理).*结构|mermaid.*(转|变).*流程图", 6),
            (r"可编辑|手工调整|无限画布", 2),
        ],
        "outputs": [".drawnix or JSON export", "PNG preview"],
        "validation": ["service and port probe", "exported file exists and is readable"],
        "fallback": ["handdrawn-argument", "editable-drawio"],
    },
    "handdrawn-argument": {
        "executor": "excalidraw-diagram",
        "patterns": [
            (r"excalidraw|手绘|手账|涂鸦|草图风|视觉论证|一图.*讲清", 5),
            (r"概念教学|证据卡片|故事化", 2),
        ],
        "outputs": [".excalidraw JSON", "rendered PNG/SVG"],
        "validation": ["JSON bindings", "render-view-fix loop", "visual review"],
        "fallback": ["whiteboard-workbench", "interactive-widget"],
    },
    "precise-technical-graphic": {
        "executor": "fireworks-tech-graph",
        "patterns": [
            (r"生成\s*gif|制作\s*gif|动画.*svg|让.*(图|svg).*动|gif", 7),
            (r"uml|er\s*(图|diagram)?|c4|svg|png|几何|geometry|云部署|事件流|可靠性|技术图", 4),
            (r"架构图|流程图|时序图|数据流图|状态机", 1),
        ],
        "outputs": ["SVG source", "PNG render", "optional GIF and motion report", "offline HTML"],
        "validation": ["SVG/XML/marker/geometry checks", "PNG visual readback"],
        "fallback": ["evidence-architecture", "interactive-widget"],
    },
    "explainer-image-set": {
        "executor": "technical-explainer-illustrator",
        "patterns": [
            (r"技术解读|技术解释图|一图看懂|仓库.*(配图|图组)|论文.*(图|配图)|技术报告.*(图|配图)", 6),
            (r"16\s*[:：]\s*9|成套|图组|事实台账|prompt.*包|提示词包", 3),
        ],
        "outputs": ["SOURCE-MANIFEST", "CLAIM-LEDGER", "VISUAL-PLAN", "image set", "QA"],
        "validation": ["source locations", "per-image route", "image and text QA"],
        "fallback": ["evidence-architecture", "precise-technical-graphic"],
    },
    "infographic-composition": {
        "executor": "antv-infographic",
        "patterns": [
            (r"信息图|信息可视化|数据故事|数据叙事|信息长图|图解海报|列表信息图|对比信息图|时间线信息图|金字塔信息图|漏斗信息图|infographic|antv\s*infographic", 7),
            (r"时间线|漏斗|金字塔|对比.*图|列表.*图", 5),
            (r"声明式.*(图|可视化)|infographic\s*(syntax|dsl)|信息图.*(html|svg|png)|编辑.*信息图", 2),
        ],
        "outputs": ["Infographic syntax source", "standalone HTML/SVG", "optional PNG"],
        "validation": [
            "template and syntax parse",
            "single compatible data family with language and icon checks",
            "browser/SVG viewBox, text-fit, and visual readback",
        ],
        "fallback": ["editorial-diagram", "precise-technical-graphic", "interactive-widget"],
        "provider_policy": "Prefer @antv/infographic or an installed AntV Infographic skill; otherwise fall back without claiming AntV rendering.",
    },
    "statistical-chart": {
        "executor": "pro-chart",
        "patterns": [
            (r"科研(?:统计)?图表|学术(?:统计)?图表|统计图表|统计分析图|出版级(?:图|图表)?|投稿级(?:图|图片)?|期刊(?:论文)?图|scientific\s+(?:chart|figure)|statistical\s+(?:chart|plot)|publication[- ]ready\s+(?:chart|figure)", 8),
            (r"箱线图|箱形图|小提琴图|散点拟合|相关性矩阵|ROC(?:\s*(?:曲线|curve))?|DCA(?:\s*(?:曲线|curve))?|PCA|RDA|校准曲线|混淆矩阵|特征重要性|随机森林(?:特征)?重要性|生存曲线|森林图|热力图|热图|显著性(?:标注)?|P\s*值|p-value|SHAP(?:\s*(?:值|summary))?|calibration curve|confusion matrix|correlation matrix|box\s*plot|violin\s*plot|forest plot|survival curve", 7),
            (r"柱状图|折线图|面积图|雷达图|桑基图|点图|散点图|组合图|多面板|bar\s+(?:chart|plot)|line\s+(?:chart|plot)|scatter\s+(?:chart|plot)", 6),
        ],
        "outputs": [
            "original data source or documented input mapping",
            "static PNG by default; PDF/SVG when requested",
            "statistics workbook/report only when actually returned by the provider",
            "reproduction script only when actually created",
        ],
        "validation": [
            "input columns, units, groups, and data provenance match the request",
            "statistical method and assumptions are named before significance annotations are used",
            "provider output exists, is non-empty, and uses the requested format and resolution",
            "CJK labels, legends, clipping, and visual readability are checked",
            "run the editable PPTX companion flow when canonical SVG is emitted",
        ],
        "fallback": [],
        "provider_policy": (
            "Discover pro-chart and its Python dependencies separately; do not claim they are available or install them silently. "
            "If unavailable, report the missing capability. Read references/statistical-chart-adapter.md before using "
            "provider statistics or promising output artifacts."
        ),
    },
    "mermaid-polish": {
        "executor": "pretty-mermaid",
        "patterns": [
            (r"pretty[\s-]*mermaid|mermaid.*(美化|主题|配色|渲染|render|theme|style|寡淡|太素|漂亮|好看|美观)", 8),
            (r"(美化|主题|配色|渲染|重绘|漂亮|好看|美观).*(mermaid|\.mmd|flowchart|sequence|state|class|er|xychart)", 7),
            (r"mermaid|\.mmd|flowchart|sequencediagram|statediagram|classdiagram|erdiagram|xychart-beta", 3),
            (r"svg|png|ascii|unicode|终端|批量", 1),
        ],
        "outputs": ["canonical .mmd source", "themed SVG", "optional PNG", "optional ASCII/Unicode preview"],
        "validation": [
            "Mermaid source is preserved and the renderer exits successfully",
            "SVG starts with <svg and has a non-empty viewBox or dimensions",
            "theme, font, edge contrast, padding, and label fit are checked",
            "PNG/ASCII output is validated when requested",
            "visual readback for CJK labels, long edges, and crowded layouts",
        ],
        "fallback": ["editorial-diagram", "precise-technical-graphic", "editable-drawio"],
        "provider_policy": "Prefer an installed pretty-mermaid provider and its bundled beautiful-mermaid CLI. If it is absent or the requested Mermaid syntax is unsupported, keep the .mmd source and fall back without claiming a Pretty Mermaid render.",
    },
    "interactive-widget": {
        "executor": "generative-ui-mcp",
        "patterns": [
            (r"可交互|交互式|widget|组件|dashboard|图表|chart|计算器|滑块|数据可视化|矩阵|时间线", 5),
            (r"html|svg|可嵌入|show-widget", 2),
        ],
        "outputs": ["single HTML/SVG widget", "optional Chart.js chart"],
        "validation": ["viewBox and text fit", "controls change the view", "local resource readback"],
        "fallback": ["animated-explainer-html", "precise-technical-graphic"],
    },
    "animated-explainer-html": {
        "executor": "science-content-ppt",
        "patterns": [
            (r"动画网页|演示网页|仿\s*ppt|轮播|录屏|科普.*(演示|可视化)|流程.*动画|动效", 5),
            (r"html|单文件|播放|缓入", 2),
        ],
        "outputs": ["single HTML presentation", "optional screenshots or video source"],
        "validation": ["browser render", "animation reset/replay", "responsive and safe area"],
        "fallback": ["interactive-widget", "evidence-architecture"],
    },
    "editorial-document": {
        "executor": "kami-or-local-document-skill",
        "patterns": [
            (r"一页纸|白皮书|报告.*(排版|图解)|ppt|slides|演示文稿|文档内嵌|落地页|作品集", 5),
            (r"图解|单页|版式|排版", 2),
        ],
        "outputs": ["HTML/PDF/PPT/Slides with embedded diagram"],
        "validation": ["page and font capacity", "rendered preview", "source fact readback"],
        "fallback": ["evidence-architecture", "interactive-widget"],
    },
    "editorial-diagram": {
        "executor": "diagram-design",
        "patterns": [
            (r"diagram\s*design|editorial\s*diagram|品牌.*(图|配色)|品牌化.*(图|视觉)|样式指南|style\s*guide|重绘.*(mermaid|draw\.?io)|mermaid.*重绘|draw\.?io.*重绘", 6),
            (r"泳道|时间线|象限|金字塔|漏斗|树状图|组织结构|venn|swot|循环|飞轮|矩阵|雷达图|分层.*图", 3),
        ],
        "outputs": ["self-contained HTML", "accessible SVG", "optional PNG and style receipt"],
        "validation": [
            "semantic pattern and density check",
            "brand/style-guide decision recorded",
            "accessible SVG title/description and text-fit checks",
            "browser or image visual readback",
        ],
        "fallback": ["infographic-composition", "precise-technical-graphic", "editorial-document"],
        "provider_policy": "Prefer diagram-design for static branded diagrams; do not silently ship its default skin into an identified brand project.",
    },
    "custom-graph-application": {
        "executor": "antv-x6-engineering",
        "patterns": [
            (r"\bx6\b|图编辑器|业务拓扑.*(应用|系统)|节点.*边.*端口|react.*vue.*(图|画布)|web.*(图|编辑)", 6),
            (r"可交互.*(编辑|拖拽)|插件|事件系统|服务端渲染", 2),
        ],
        "outputs": ["editable web application source", "tests", "export sample"],
        "validation": ["build/type checks", "browser interaction", "export/readback"],
        "fallback": ["editable-drawio", "whiteboard-workbench"],
    },
    "preview-and-qa": {
        "executor": "svg-preview-or-local-browser",
        "patterns": [
            (r"预览|打开.*svg|检查.*svg|核对.*裁切|浏览器显示|显示不对|黑色背景", 6),
            (r"inspect|preview|render.*check", 2),
        ],
        "outputs": ["preview result", "optional fixed copy"],
        "validation": ["XML parse", "browser/Inkscape visual inspection"],
        "fallback": ["precise-technical-graphic"],
    },
    "evidence-architecture": {
        "executor": "archify",
        "patterns": [
            (r"架构|流程|时序|数据流|生命周期|状态机|审批|ci\s*/?\s*cd|调用链|数据血缘|系统图", 4),
            (r"仓库|代码库|系统|服务|接口|缓存|数据库|消息队列", 2),
        ],
        "outputs": ["Typed JSON IR", "standalone HTML", "optional PNG/SVG/WebM/share card"],
        "validation": ["schema/layout/route/label clearance checks", "HTML/SVG readback"],
        "fallback": ["precise-technical-graphic", "interactive-widget"],
    },
}


EDITABLE_PPTX_COMPANION: dict[str, Any] = {
    "required_when": "the selected route emits a canonical SVG or static HTML visual",
    "source_preference": [
        "canonical ppt-ready.svg",
        "standalone SVG",
        "self-contained/static HTML containing an inline SVG",
    ],
    "emitter": "scripts/emit_editable_pptx.py",
    "exporter": "PPT Master",
    "format": "native DrawingML .pptx; supported text and geometry remain editable",
    "validation": [
        "PPT Master SVG quality checker",
        "native export postflight",
        "PPTX package/object inspection",
        "LibreOffice or browser visual readback when available",
    ],
    "fallback": "report missing capability and never omit the companion silently",
}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def score_routes(text: str) -> list[tuple[str, float, list[str]]]:
    normalized = normalize(text)
    scored: list[tuple[str, float, list[str]]] = []
    for route_id, route in ROUTES.items():
        score = 0.0
        reasons: list[str] = []
        for pattern, weight in route["patterns"]:
            if re.search(pattern, normalized, flags=re.IGNORECASE):
                score += weight
                reasons.append(pattern)
        if score:
            scored.append((route_id, score, reasons))
    scored.sort(key=lambda item: (-item[1], item[0]))
    return scored


def secondary_routes(text: str, primary: str) -> list[str]:
    normalized = normalize(text)
    candidates: list[str] = []
    if re.search(r"(?:可编辑\s*)?(?:pptx?|演示文稿)|svg\s*(?:转|转换|导出).*(?:pptx?|ppt)|pptx?.*(?:可编辑|伴随)", normalized):
        if primary != "editorial-document":
            candidates.append("editorial-document")
    if primary == "evidence-architecture" and re.search(r"信息图|infographic|数据故事|数据叙事", normalized):
        candidates.append("infographic-composition")
    if primary == "infographic-composition" and re.search(r"品牌|style\s*guide|mermaid|draw\.?io|重绘", normalized):
        candidates.append("editorial-diagram")
    if primary == "infographic-composition" and re.search(r"交互|dashboard|widget|动画|播放", normalized):
        candidates.append("interactive-widget")
    if primary == "infographic-composition" and re.search(r"ppt|slides|报告|一页纸|白皮书", normalized):
        candidates.append("editorial-document")
    if primary == "mermaid-polish" and re.search(r"品牌|style\s*guide|可访问|accessible|自包含|品牌规范", normalized):
        candidates.append("editorial-diagram")
    if primary == "editorial-diagram" and re.search(r"pretty[\s-]*mermaid|mermaid|\.mmd", normalized):
        candidates.append("mermaid-polish")
    if primary == "editable-drawio" and re.search(r"pretty[\s-]*mermaid|mermaid|\.mmd", normalized) and re.search(r"美化|主题|配色|渲染|寡淡|太素|漂亮|好看", normalized):
        candidates.append("mermaid-polish")
    if primary == "editorial-diagram" and re.search(r"ppt|slides|报告|一页纸|白皮书", normalized):
        candidates.append("editorial-document")
    if primary == "codebase-knowledge-graph" and re.search(r"架构|流程|地图|可视化", normalized):
        candidates.append("evidence-architecture")
    if primary == "evidence-architecture" and re.search(r"svg|png|gif|uml|er|几何", normalized):
        candidates.append("precise-technical-graphic")
    if primary == "evidence-architecture" and re.search(r"ppt|slides|一页纸|报告", normalized):
        candidates.append("editorial-document")
    if primary == "explainer-image-set" and re.search(r"架构|流程|svg|png", normalized):
        candidates.append("precise-technical-graphic")
    if primary == "whiteboard-workbench" and re.search(r"正式|交付|draw\.?io|svg|png", normalized):
        candidates.append("editable-drawio")
    if primary == "interactive-widget" and re.search(r"动画|播放|录屏", normalized):
        candidates.append("animated-explainer-html")
    if primary == "animated-explainer-html" and re.search(r"组件|chart|图表|交互", normalized):
        candidates.append("interactive-widget")
    if primary == "editorial-document" and re.search(r"架构|流程|svg|数据流", normalized):
        candidates.append("evidence-architecture")
    return list(dict.fromkeys(route for route in candidates if route != primary))[:2]


def build_plan(text: str) -> dict[str, Any]:
    normalized = normalize(text)
    scored = score_routes(text)
    if not scored:
        primary = "evidence-architecture"
        score = 0.0
        matched: list[str] = []
    else:
        primary, score, matched = scored[0]

    # Explicit editable formats and accessibility/brand constraints outrank a
    # renderer preference. Mermaid polish is a rendering layer, not a reason
    # to discard a requested Draw.io source or accessible static artifact.
    if re.search(r"draw\.?io|\.drawio|xml", normalized) and re.search(r"可编辑|继续修改|导出|转换|转成|生成", normalized):
        primary = "editable-drawio"
        score = next((item[1] for item in scored if item[0] == primary), score)
        matched = next((item[2] for item in scored if item[0] == primary), matched)
    elif re.search(r"品牌|style\s*guide|可访问|accessible|自包含|品牌规范", normalized) and re.search(r"mermaid|\.mmd|draw\.?io", normalized):
        primary = "editorial-diagram"
        score = next((item[1] for item in scored if item[0] == primary), score)
        matched = next((item[2] for item in scored if item[0] == primary), matched)
    elif (
        re.search(r"可交互|交互式|dashboard|chart\.?js|交互组件", normalized)
        and not re.search(r"(?:不要|不需要|无需|不是|非).{0,5}(?:交互|dashboard|chart)", normalized)
        and any(item[0] == "statistical-chart" for item in scored)
    ):
        primary = "interactive-widget"
        score = next((item[1] for item in scored if item[0] == primary), score)
        matched = next((item[2] for item in scored if item[0] == primary), matched)

    ambiguous = not scored or score < 4 or (len(scored) > 1 and scored[0][1] - scored[1][1] < 1.5)
    generic_request = bool(re.fullmatch(r"(帮我)?(画个图|做个图|做可视化|画图|可视化)", normalized))
    needs_clarification = generic_request or not scored
    route = ROUTES[primary]
    requested_editable_pptx = bool(
        re.search(
            r"(?:可编辑\s*)?(?:pptx?|演示文稿)|svg\s*(?:转|转换|导出).*(?:pptx?|ppt)|pptx?.*(?:可编辑|伴随)",
            normalized,
        )
    )

    reasons = [
        f"主路由 {primary} 命中 {len(matched)} 组意图信号",
        "先选择最小充分的执行器，再考虑协作路由",
    ]
    if ambiguous and not needs_clarification:
        reasons.append("存在近邻路由，按明确输出格式和事实风险做最终裁决")
    if needs_clarification:
        reasons.append("请求缺少关系类型或目标格式，不能可靠决定唯一渲染器")
    if requested_editable_pptx:
        reasons.append("请求包含可编辑 PPTX 要求，主图源完成后追加 PPT Master 原生伴随导出")

    output_contract = list(route["outputs"])
    output_contract.append("native editable PPTX companion when canonical SVG or static HTML is emitted")
    companion = dict(EDITABLE_PPTX_COMPANION)
    companion["requested"] = requested_editable_pptx

    return {
        "schema_version": "1.0",
        "request": text,
        "route": primary,
        "primary_executor": route["executor"],
        "secondary_routes": secondary_routes(text, primary),
        "confidence": round(min(0.99, 0.35 + score / 14), 2),
        "reasons": reasons,
        "matched_signals": matched,
        "output_contract": output_contract,
        "editable_pptx_companion": companion,
        "validation": route["validation"],
        "fallback": route["fallback"],
        "provider_policy": route.get("provider_policy"),
        "needs_clarification": needs_clarification,
        "clarification": (
            "请补充：最终要可编辑文件、可直接打开的 HTML，还是图片/PPT？"
            if needs_clarification
            else None
        ),
        "source_evidence_required": primary
        in {
            "codebase-knowledge-graph",
            "evidence-architecture",
            "explainer-image-set",
            "precise-technical-graphic",
            "infographic-composition",
            "statistical-chart",
            "editorial-diagram",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Route a diagram request.")
    parser.add_argument("--text", help="Request text. Reads stdin when omitted.")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON.")
    args = parser.parse_args()
    text = args.text if args.text is not None else sys.stdin.read()
    if not text.strip():
        parser.error("provide --text or stdin")
    plan = build_plan(text)
    print(json.dumps(plan, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
