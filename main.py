from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nimbus.db"


BLOG_SEED = [
    {
        "slug": "renewal-crm-gap",
        "tag": "Featured",
        "title": "为什么很多 SaaS 团队已经有 CRM，却还是做不好续费治理？",
        "summary": "CRM 记录的是信息，续费治理需要的是编排机制。最大的断层通常发生在信号定义、责任归属和管理层复盘。",
        "body": [
            "第一层断层是信号。很多团队并不知道什么行为真的代表流失风险，因此只能依赖客户经理经验判断。",
            "第二层断层是动作。即使识别了风险，也没有规则把客户成功、产品和商务动作串起来。",
            "第三层断层是经营复盘。团队讨论的是个案，而不是可规模化复制的模式。",
        ],
        "fit": "适合已经有 CRM、CSM 团队和续费目标的 B2B SaaS 组织",
    },
    {
        "slug": "health-score",
        "tag": "Playbook",
        "title": "如何定义真正可执行的客户健康分",
        "summary": "健康分不应该只是看板指标，而应该是动作触发器。",
        "body": [
            "把使用频率、关键功能深度、工单密度和商务互动拆成不同层级。",
            "先定义哪些信号会触发跟进，再决定是否纳入综合分。",
            "好的健康分体系，最终会减少争论而不是制造更多噪音。",
        ],
        "fit": "适合客户成功团队已开始做分层运营的产品公司",
    },
    {
        "slug": "shared-language",
        "tag": "Revenue Ops",
        "title": "销售、交付、客户成功如何共用一套经营语言",
        "summary": "统一阶段定义、移交条件和复盘口径，是组织协作真正的分水岭。",
        "body": [
            "如果销售讲的是商机阶段，交付讲的是项目状态，客户成功讲的是健康分，团队很难形成统一事实。",
            "Revenue OS 的价值在于把这些视角收敛成一条主线。",
            "这样管理层看的不是碎片报告，而是客户旅程是否顺畅。",
        ],
        "fit": "适合跨职能团队开始规模化协作的增长阶段公司",
    },
    {
        "slug": "expansion-signals",
        "tag": "Expansion",
        "title": "增购机会识别，为什么不能只靠客户经理经验",
        "summary": "增购往往不是突然发生，而是由多个弱信号逐步汇聚。",
        "body": [
            "关键功能使用深度提升、组织角色扩散和商务互动活跃，往往是升级前兆。",
            "如果只靠人工经验，很难在最佳窗口前完成识别。",
            "系统应该帮助团队在窗口期前完成提示与编排。",
        ],
        "fit": "适合已经进入老客增购阶段的产品团队",
    },
    {
        "slug": "automation-order",
        "tag": "Ops",
        "title": "从线索评分到客户分层，哪些环节最适合先自动化",
        "summary": "优先自动化高频、高重复、高跨团队成本的环节。",
        "body": [
            "线索评分、试用分层、续费风险提醒是最容易率先见效的三块。",
            "不要从最复杂的流程开始，而要从组织最频繁做错的动作开始。",
            "先拿到一个正反馈回路，再扩展到更长链路的编排。",
        ],
        "fit": "适合准备引入自动化但还没有系统方法的团队",
    },
    {
        "slug": "leadership-review",
        "tag": "Leadership",
        "title": "管理层经营周会，应该看什么而不是问什么",
        "summary": "经营周会的重点应该是趋势和决策，而不是追问事实。",
        "body": [
            "系统应该提前聚合风险账户、关键机会和跨团队阻塞点。",
            "这样周会讨论的是资源分配和优先级，而不是临时查数。",
            "好系统会让管理动作更早，而不是让追问更频繁。",
        ],
        "fit": "适合管理层已经开始重视经营节奏治理的团队",
    },
]

CASE_SEED = [
    {
        "slug": "blueport",
        "segment": "Scale",
        "company": "Blueport",
        "title": "从三套口径到同一份客户旅程",
        "summary": "销售、交付、客户成功各看各的表，导致管理层无法统一判断瓶颈。",
        "actions": [
            "统一客户阶段定义和交接标准",
            "把关键经营指标映射到同一驾驶舱",
            "为交接节点建立自动化提醒和审批",
        ],
        "result": ["+24% SQL 到赢单转化", "-35% 跨团队交接时间", "+18% 增购覆盖率"],
        "fit": "适合职能分工明确但协作链条较长的增长团队",
    },
    {
        "slug": "stackflow",
        "segment": "Retention",
        "company": "Stackflow",
        "title": "把续费治理从事后补救改成事前经营",
        "summary": "风险信号出现太晚，客户成功总在被动灭火。",
        "actions": [
            "建立使用、工单、商务三类风险信号模型",
            "为 CSM 设计多级干预 Playbook",
            "把高风险客户自动推送到周会复盘列表",
        ],
        "result": ["92% 高风险识别准确率", "-28% 流失客户数", "11 天 平均提前预警时间"],
        "fit": "适合续费业务体量上升、需要前置治理的团队",
    },
    {
        "slug": "upmesh",
        "segment": "Management",
        "company": "Upmesh",
        "title": "让管理层第一次看到完整收入漏斗",
        "summary": "增长期引入多条销售线后，组织缺少统一归因和经营复盘。",
        "actions": [
            "整合投放、销售、客户成功三侧数据",
            "建立管理层经营驾驶舱",
            "把周会目标从汇报进度改成经营决策",
        ],
        "result": ["+19% 增购收入贡献", "3 周 完整上线周期", "1 张图 管理层经营看板"],
        "fit": "适合需要统一经营视角的规模化 SaaS 团队",
    },
]

ACCOUNT_SEED = [
    {"name": "Blueport Enterprise", "owner": "Mia", "stage": "Renewal", "health": "good", "score": 86},
    {"name": "Stackflow APAC", "owner": "Jason", "stage": "Risk Watch", "health": "risk", "score": 54},
    {"name": "Upmesh Growth", "owner": "Tina", "stage": "Expansion", "health": "watch", "score": 69},
    {"name": "Alphanova Suite", "owner": "Ryan", "stage": "Onboarding", "health": "good", "score": 90},
    {"name": "Orbital Cloud", "owner": "Luna", "stage": "Adoption", "health": "watch", "score": 72},
]

TASK_SEED = [
    {"title": "为 Stackflow APAC 启动高风险干预", "owner": "CSM Team", "priority": "高优先级", "desc": "建议安排产品顾问 + 商务联合回访。", "status": "pending"},
    {"title": "向 Upmesh 推送升级方案 B", "owner": "AE Team", "priority": "增购机会", "desc": "检测到 3 个新部门活跃使用高级模块。", "status": "pending"},
    {"title": "复盘 Blueport 本周高层周会", "owner": "RevOps", "priority": "复盘", "desc": "整理成功动作并固化为新模板。", "status": "done"},
]

FEED_SEED = [
    {"title": "健康分更新", "text": "Stackflow APAC 连续 3 天关键功能使用下降，系统已提升风险等级。", "time": "刚刚"},
    {"title": "Playbook 执行", "text": "Blueport 的续费复盘任务已自动分配给 CSM 与 AE。", "time": "6 分钟前"},
    {"title": "增购机会", "text": "Upmesh 新增 2 个部门管理员账号，建议发起扩容沟通。", "time": "12 分钟前"},
]

FOCUS_SEED = {
    "title": "优先处理 Stackflow APAC 的续费风险",
    "text": "这是当前最值得管理层关注的账户：健康分跌破 55，工单升级频率增加，但商务负责人尚未介入。",
    "points": [
        "48 小时内安排产品顾问参与复盘电话",
        "同步检查合同到期时间与折扣策略",
        "将账户列入本周经营周会前 3 议题",
    ],
}

DEMO_USER = {
    "email": "demo@nimbusos.ai",
    "name": "Lin",
    "password": "demo123456",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def seed_table(conn: sqlite3.Connection, table: str, rows: list[dict[str, Any]], columns: list[str]) -> None:
    count = conn.execute(f"SELECT COUNT(*) AS count FROM {table}").fetchone()["count"]
    if count:
        return

    placeholders = ", ".join("?" for _ in columns)
    column_sql = ", ".join(columns)
    values = [tuple(row[column] for column in columns) for row in rows]
    conn.executemany(f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})", values)


def init_db() -> None:
    with closing(get_conn()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT,
                company TEXT,
                team_size TEXT,
                pain_point TEXT,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS blog_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                tag TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                body_json TEXT NOT NULL,
                fit TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS case_studies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                segment TEXT NOT NULL,
                company TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                actions_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                fit TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dashboard_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                owner TEXT NOT NULL,
                stage TEXT NOT NULL,
                health TEXT NOT NULL,
                score INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dashboard_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                owner TEXT NOT NULL,
                priority TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dashboard_feed (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                time_label TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dashboard_focus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                points_json TEXT NOT NULL
            );
            """
        )

        user_count = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
        if not user_count:
            conn.execute(
                "INSERT INTO users (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (DEMO_USER["email"], DEMO_USER["name"], hash_password(DEMO_USER["password"]), utc_now()),
            )

        seed_table(
            conn,
            "blog_articles",
            [{**row, "body_json": json.dumps(row["body"], ensure_ascii=False)} for row in BLOG_SEED],
            ["slug", "tag", "title", "summary", "body_json", "fit"],
        )
        seed_table(
            conn,
            "case_studies",
            [
                {
                    **row,
                    "actions_json": json.dumps(row["actions"], ensure_ascii=False),
                    "result_json": json.dumps(row["result"], ensure_ascii=False),
                }
                for row in CASE_SEED
            ],
            ["slug", "segment", "company", "title", "summary", "actions_json", "result_json", "fit"],
        )
        seed_table(conn, "dashboard_accounts", ACCOUNT_SEED, ["name", "owner", "stage", "health", "score"])
        seed_table(
            conn,
            "dashboard_tasks",
            [{**row, "description": row["desc"]} for row in TASK_SEED],
            ["title", "owner", "priority", "description", "status"],
        )
        seed_table(
            conn,
            "dashboard_feed",
            [{"title": row["title"], "text": row["text"], "time_label": row["time"], "created_at": utc_now()} for row in FEED_SEED],
            ["title", "text", "time_label", "created_at"],
        )
        focus_count = conn.execute("SELECT COUNT(*) AS count FROM dashboard_focus").fetchone()["count"]
        if not focus_count:
            conn.execute(
                "INSERT INTO dashboard_focus (title, text, points_json) VALUES (?, ?, ?)",
                (FOCUS_SEED["title"], FOCUS_SEED["text"], json.dumps(FOCUS_SEED["points"], ensure_ascii=False)),
            )

        conn.commit()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LeadRequest(BaseModel):
    source: str
    name: str | None = None
    email: EmailStr
    company: str | None = None
    team_size: str | None = None
    pain_point: str | None = None


def health_label(value: str) -> str:
    return {"good": "稳定", "watch": "关注", "risk": "风险"}.get(value, value)


def serialize_blog(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "slug": row["slug"],
        "tag": row["tag"],
        "title": row["title"],
        "summary": row["summary"],
        "body": json.loads(row["body_json"]),
        "fit": row["fit"],
    }


def serialize_case(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "slug": row["slug"],
        "segment": row["segment"],
        "company": row["company"],
        "title": row["title"],
        "summary": row["summary"],
        "actions": json.loads(row["actions_json"]),
        "result": json.loads(row["result_json"]),
        "fit": row["fit"],
    }


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录")

    token = authorization.replace("Bearer ", "", 1)
    with closing(get_conn()) as conn:
        row = conn.execute(
            """
            SELECT users.id, users.email, users.name
            FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token = ?
            """,
            (token,),
        ).fetchone()

    if not row:
        raise HTTPException(status_code=401, detail="会话已失效")

    return {"id": row["id"], "email": row["email"], "name": row["name"], "token": token}


app = FastAPI(title="NimbusOS Prototype API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict[str, Any]:
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email.lower(),)).fetchone()
        if not user or user["password_hash"] != hash_password(payload.password):
            raise HTTPException(status_code=401, detail="邮箱或密码错误")

        token = secrets.token_urlsafe(24)
        conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, user["id"], utc_now()))
        conn.commit()

    return {"token": token, "user": {"email": user["email"], "name": user["name"]}}


@app.get("/api/auth/session")
def session(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"email": user["email"], "name": user["name"]}


@app.get("/api/blogs")
def list_blogs() -> dict[str, Any]:
    with closing(get_conn()) as conn:
        rows = conn.execute("SELECT * FROM blog_articles ORDER BY id").fetchall()
    return {"items": [serialize_blog(row) for row in rows]}


@app.get("/api/cases")
def list_cases() -> dict[str, Any]:
    with closing(get_conn()) as conn:
        rows = conn.execute("SELECT * FROM case_studies ORDER BY id").fetchall()
    return {"items": [serialize_case(row) for row in rows]}


@app.post("/api/leads")
def create_lead(payload: LeadRequest) -> dict[str, Any]:
    with closing(get_conn()) as conn:
        cursor = conn.execute(
            """
            INSERT INTO leads (name, email, company, team_size, pain_point, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name,
                payload.email.lower(),
                payload.company,
                payload.team_size,
                payload.pain_point,
                payload.source,
                utc_now(),
            ),
        )
        conn.commit()
    return {"id": cursor.lastrowid, "message": "lead created"}


@app.get("/api/dashboard")
def get_dashboard(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    del user
    with closing(get_conn()) as conn:
        accounts = conn.execute("SELECT * FROM dashboard_accounts ORDER BY score DESC").fetchall()
        tasks = conn.execute("SELECT * FROM dashboard_tasks ORDER BY id").fetchall()
        feed = conn.execute("SELECT * FROM dashboard_feed ORDER BY id DESC LIMIT 12").fetchall()
        focus = conn.execute("SELECT * FROM dashboard_focus ORDER BY id DESC LIMIT 1").fetchone()

    risk_count = sum(1 for row in accounts if row["health"] == "risk")
    playbook_count = len(tasks) * 48 + 2

    return {
        "metrics": {
            "pipeline_coverage": "3.6x",
            "renewal_risk": risk_count,
            "playbooks_fired": playbook_count,
            "expansion_forecast": "¥2.1M",
        },
        "accounts": [
            {
                "id": row["id"],
                "name": row["name"],
                "owner": row["owner"],
                "stage": row["stage"],
                "health": row["health"],
                "health_label": health_label(row["health"]),
                "score": row["score"],
            }
            for row in accounts
        ],
        "tasks": [
            {
                "id": row["id"],
                "title": row["title"],
                "owner": row["owner"],
                "priority": row["priority"],
                "desc": row["description"],
                "status": row["status"],
            }
            for row in tasks
        ],
        "feed": [{"id": row["id"], "title": row["title"], "text": row["text"], "time": row["time_label"]} for row in feed],
        "focus": {
            "title": focus["title"],
            "text": focus["text"],
            "points": json.loads(focus["points_json"]),
        },
    }


@app.post("/api/dashboard/tasks/{task_id}/complete")
def complete_task(task_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    del user
    with closing(get_conn()) as conn:
        task = conn.execute("SELECT title FROM dashboard_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        conn.execute("UPDATE dashboard_tasks SET status = 'done' WHERE id = ?", (task_id,))
        conn.execute(
            "INSERT INTO dashboard_feed (title, text, time_label, created_at) VALUES (?, ?, ?, ?)",
            ("任务完成", f"{task['title']} 已被标记为完成。", "刚刚", utc_now()),
        )
        conn.commit()
    return {"message": "ok"}


@app.post("/api/dashboard/tasks/{task_id}/follow-up")
def follow_up_task(task_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    del user
    with closing(get_conn()) as conn:
        task = conn.execute("SELECT title FROM dashboard_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        conn.execute(
            "INSERT INTO dashboard_feed (title, text, time_label, created_at) VALUES (?, ?, ?, ?)",
            ("周会关注", f"{task['title']} 已加入管理层周会关注列表。", "刚刚", utc_now()),
        )
        conn.commit()
    return {"message": "ok"}


@app.post("/api/dashboard/feed/simulate")
def simulate_feed(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    del user
    with closing(get_conn()) as conn:
        conn.execute(
            "INSERT INTO dashboard_feed (title, text, time_label, created_at) VALUES (?, ?, ?, ?)",
            ("新模拟事件", "系统检测到新客户使用跃迁，建议自动推送增购 Playbook。", "刚刚", utc_now()),
        )
        conn.commit()
    return {"message": "ok"}


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/index.html")


app.mount("/", StaticFiles(directory=BASE_DIR, html=True), name="static")
