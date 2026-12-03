"""作业登记：给提交表单打周次标签、回复「收到」，并把全部提交汇总成 docs/submissions.json。

只用标准库，由 .github/workflows/submissions.yml 调用：
  python3 -I scripts/submissions.py label     # 处理刚开或刚改的那一条
  python3 -I scripts/submissions.py collect   # 重新汇总全部提交
"""

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "Minrit/trainee-2027")
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
CST = timezone(timedelta(hours=8))
OUT = Path(__file__).resolve().parent.parent / "docs" / "submissions.json"
SUBMIT_LABEL = "作业"

# 周次、文件夹、截止时间（北京时间当天 23:59 截止）
WEEKS = [
    (1, "第 1 周 · 命令行与 Git", "2026-12-09"),
    (2, "第 2 周 · Python 入门", "2026-12-16"),
    (3, "第 3 周 · 网络、HTTP、JSON、SQL", "2026-12-23"),
    (4, "第 4 周 · 阶段一结业项目", "2026-12-29"),
    (5, "第 5 周 · 云计算基础", "2027-01-10"),
    (6, "第 6 周 · IT 硬件概述", "2027-01-17"),
    (7, "第 7 周 · ZStack 存储虚拟化基础", "2027-01-24"),
    (8, "第 8 周 · ZCCC / ZCCT 认证", "2027-01-31"),
    (9, "第 9 周 · 大模型是什么", "2027-02-04"),
    (10, "第 10 周 · 提示词、RAG、智能体、工具", "2027-02-21"),
    (11, "第 11 周 · 阶段三实操考核", "2027-02-26"),
]
WEEK_BY_TEXT = {text: n for n, text, _ in WEEKS}


def week_label(n: int) -> str:
    return f"第{n:02d}周"


def due_at(day: str) -> datetime:
    return datetime.fromisoformat(day).replace(hour=23, minute=59, second=59, tzinfo=CST)


def call(method: str, path: str, body=None):
    url = path if path.startswith("http") else f"{API}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        link = resp.headers.get("Link", "")
    return (json.loads(raw) if raw else None), link


def parse_form(body: str) -> dict:
    """GitHub 表单提交后正文是「### 标题\\n\\n值」的段落。"""
    fields = {}
    for block in re.split(r"^### ", body or "", flags=re.M)[1:]:
        title, _, value = block.partition("\n")
        value = value.strip()
        fields[title.strip()] = "" if value == "_No response_" else value
    return fields


def read_submission(issue: dict) -> dict:
    f = parse_form(issue.get("body") or "")
    week_text = f.get("第几周的作业", "")
    return {
        "name": f.get("姓名", "").strip(),
        "week": WEEK_BY_TEXT.get(week_text),
        "weekText": week_text,
        "link": f.get("作业链接", "").strip(),
    }


def check_link(link: str, login: str, week: int):
    """返回给学生看的提示；链接看起来没问题时返回 None。"""
    m = re.match(r"^https://github\.com/([^/\s]+)/([^/\s]+)(/.*)?$", link)
    if not m:
        return "作业链接要是 GitHub 上的地址，形如 `https://github.com/你的用户名/trainee-homework/tree/main/week01`。"
    owner = m.group(1)
    if owner.lower() != login.lower():
        return f"作业链接里的仓库属于 `{owner}`，不是你自己（`{login}`）的。请贴你自己作业仓库里的链接。"
    folder = f"week{week:02d}"
    if folder not in (m.group(3) or ""):
        return f"链接里没有看到 `{folder}/` 文件夹。第 {week} 周的作业请放进 `{folder}/`，再贴这个文件夹的链接。"
    return None


def ensure_label(name: str, color: str, description: str):
    try:
        call("GET", f"/repos/{REPO}/labels/{urllib.parse.quote(name)}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        call("POST", f"/repos/{REPO}/labels", {"name": name, "color": color, "description": description})


def cmd_label():
    number = os.environ["ISSUE_NUMBER"]
    action = os.environ.get("EVENT_ACTION", "opened")
    issue, _ = call("GET", f"/repos/{REPO}/issues/{number}")
    if SUBMIT_LABEL not in {l["name"] for l in issue["labels"]}:
        return
    sub = read_submission(issue)
    login = issue["user"]["login"]
    if sub["week"] is None:
        return
    week = sub["week"]

    # 周次标签：只留当前这一周
    want = week_label(week)
    ensure_label(want, "0d6b7d", WEEKS[week - 1][1])
    for l in issue["labels"]:
        if re.fullmatch(r"第\d{2}周", l["name"]) and l["name"] != want:
            call("DELETE", f"/repos/{REPO}/issues/{number}/labels/{urllib.parse.quote(l['name'])}")
    call("POST", f"/repos/{REPO}/issues/{number}/labels", {"labels": [want]})

    # 标题统一成「第 N 周 · 姓名」，方便按周找
    title = f"第 {week} 周 · {sub['name'] or login}"
    if issue["title"] != title:
        call("PATCH", f"/repos/{REPO}/issues/{number}", {"title": title})

    if action != "opened":
        return
    created = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00")).astimezone(CST)
    late = created > due_at(WEEKS[week - 1][2])
    lines = [f"收到，记为 **{WEEKS[week - 1][1]}**。"]
    if late:
        lines.append(f"这周的截止时间是 {WEEKS[week - 1][2]} 23:59，这次算迟交。")
    hint = check_link(sub["link"], login, week)
    if hint:
        lines.append(f"⚠️ {hint} 改好后点这条右上角的「…」→「Edit」直接改链接，不用重新提交。")
    lines.append("老师看完会在这里留言，并把这条关掉。")
    call("POST", f"/repos/{REPO}/issues/{number}/comments", {"body": "\n\n".join(lines)})


def cmd_collect():
    rows = []
    url = f"{API}/repos/{REPO}/issues?state=all&labels={urllib.parse.quote(SUBMIT_LABEL)}&per_page=100"
    while url:
        page, link = call("GET", url)
        for issue in page:
            if "pull_request" in issue:
                continue
            sub = read_submission(issue)
            if sub["week"] is None:
                continue
            created = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00")).astimezone(CST)
            rows.append({
                "number": issue["number"],
                "url": issue["html_url"],
                "login": issue["user"]["login"],
                "name": sub["name"],
                "week": sub["week"],
                "link": sub["link"],
                "submittedAt": created.isoformat(timespec="minutes"),
                "late": created > due_at(WEEKS[sub["week"] - 1][2]),
                "reviewed": issue["state"] == "closed",
            })
        m = re.search(r'<([^>]+)>;\s*rel="next"', link or "")
        url = m.group(1) if m else None
    rows.sort(key=lambda r: (r["login"].lower(), r["week"], r["number"]))
    data = {
        "weeks": [{"week": n, "title": t, "due": d} for n, t, d in WEEKS],
        "submissions": rows,
    }
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    old = OUT.read_text() if OUT.exists() else ""
    # 只有内容变了才写，避免每次都产生一个空提交
    if json.loads(old or "{}") != data:
        OUT.write_text(text)


if __name__ == "__main__":
    {"label": cmd_label, "collect": cmd_collect}[sys.argv[1]]()
