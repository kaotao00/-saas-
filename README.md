# NimbusOS SaaS Prototype

中文 | [English](#english)

一个完整的 SaaS 官网 + 产品原型项目，包含品牌官网、内容页面、登录流程、Revenue OS 控制台，以及 FastAPI + SQLite 后端接口。

## 项目简介

- 多页面官网：`index.html`、`pricing.html`、`about.html`、`contact.html`
- 内容页面：`blog.html`、`cases.html`
- 产品原型：`login.html`、`dashboard.html`
- 后端服务：FastAPI + SQLite
- 真实接口：登录、会话、线索提交、博客、案例、控制台数据

## 功能特性

- 支持完整站点导航与响应式布局
- 登录后进入交互式控制台原型
- 博客页支持分类筛选与详情切换
- 案例页支持分类筛选与详情面板
- 联系表单会真实写入 SQLite 数据库
- 控制台支持任务完成、加入周会、模拟新增动态

## 技术栈

- 前端：HTML、CSS、Vanilla JavaScript
- 后端：FastAPI
- 数据库：SQLite
- 服务启动：Uvicorn

## 项目结构

```text
saas_homepage/
  about.html
  app.js
  blog.html
  cases.html
  contact.html
  dashboard.html
  index.html
  login.html
  main.py
  pricing.html
  requirements.txt
  styles.css
```

## 快速开始

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

浏览器打开：`http://127.0.0.1:8000`

## 演示账号

- 邮箱：`demo@nimbusos.ai`
- 密码：`demo123456`

## 演示流程

1. 打开首页 `http://127.0.0.1:8000`
2. 进入 `login.html`
3. 使用演示账号登录
4. 查看 `dashboard.html` 中的经营概览、客户健康、任务队列和动态流
5. 回到 `blog.html` 和 `cases.html` 体验真实接口驱动的内容切换

## API

- `GET /api/health`
- `POST /api/auth/login`
- `GET /api/auth/session`
- `POST /api/leads`
- `GET /api/blogs`
- `GET /api/cases`
- `GET /api/dashboard`
- `POST /api/dashboard/tasks/{id}/complete`
- `POST /api/dashboard/tasks/{id}/follow-up`
- `POST /api/dashboard/feed/simulate`

## 说明

- SQLite 文件会在首次启动时自动初始化
- 项目自带演示内容和默认账号
- `.gitignore` 已排除 `nimbus.db`、`.venv` 和缓存文件

## English

This is a complete SaaS marketing site + product prototype, including a branded website, content pages, login flow, Revenue OS dashboard, and a FastAPI + SQLite backend.

### Overview

- Multi-page website: `index.html`, `pricing.html`, `about.html`, `contact.html`
- Content pages: `blog.html`, `cases.html`
- Product prototype: `login.html`, `dashboard.html`
- Backend service: FastAPI + SQLite
- Real APIs for auth, session, lead capture, blogs, cases, and dashboard data

### Features

- Full-site navigation with responsive layout
- Interactive dashboard after login
- Blog filtering and article detail switching
- Case study filtering and detail panel updates
- Contact form writes real data into SQLite
- Dashboard supports task completion, weekly review actions, and simulated feed events

### Tech Stack

- Frontend: HTML, CSS, Vanilla JavaScript
- Backend: FastAPI
- Database: SQLite
- Runtime: Uvicorn

### Project Structure

```text
saas_homepage/
  about.html
  app.js
  blog.html
  cases.html
  contact.html
  dashboard.html
  index.html
  login.html
  main.py
  pricing.html
  requirements.txt
  styles.css
```

### Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open: `http://127.0.0.1:8000`

### Demo Account

- Email: `demo@nimbusos.ai`
- Password: `demo123456`

### Demo Flow

1. Open `http://127.0.0.1:8000`
2. Go to `login.html`
3. Sign in with the demo account
4. Explore `dashboard.html` for metrics, account health, tasks, and live feed
5. Visit `blog.html` and `cases.html` to see API-driven filtering and detail rendering

### API

- `GET /api/health`
- `POST /api/auth/login`
- `GET /api/auth/session`
- `POST /api/leads`
- `GET /api/blogs`
- `GET /api/cases`
- `GET /api/dashboard`
- `POST /api/dashboard/tasks/{id}/complete`
- `POST /api/dashboard/tasks/{id}/follow-up`
- `POST /api/dashboard/feed/simulate`

### Notes

- The SQLite database is initialized automatically on first run
- Demo content and a default account are included
- `.gitignore` excludes `nimbus.db`, `.venv`, and cache files
