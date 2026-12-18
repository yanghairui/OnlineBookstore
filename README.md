# 拾光书屋（Online Bookstore）

一个基于 Django 开发的在线书店系统，提供图书浏览、用户注册登录、购物车、订单管理、模拟支付、图书评价等功能，并配备 Django Admin 后台管理界面。

本项目主要用于学习和演示 Django Web 开发中的用户认证、数据库设计、业务流程处理、后台管理和前后端交互。

## 一、项目简介

## 目录

- [一、项目简介](#一项目简介)
- [二、项目运行截图](#二项目运行截图)
- [三、主要功能](#三主要功能)
  - [1. 图书管理](#1-图书管理)
  - [2. 用户系统](#2-用户系统)
  - [3. 购物车](#3-购物车)
  - [4. 订单管理](#4-订单管理)
  - [5. 模拟支付](#5-模拟支付)
  - [6. 图书评价](#6-图书评价)
  - [7. 物流与站内消息](#7-物流与站内消息)
  - [8. 后台管理与数据分析](#8-后台管理与数据分析)
- [四、技术栈](#四技术栈)
- [五、开发环境准备与软件安装](#五开发环境准备与软件安装)
- [六、项目运行环境](#六项目运行环境)
- [七、本地环境配置](#七本地环境配置)
- [八、演示数据库说明](#八演示数据库说明)
- [九、项目目录结构](#九项目目录结构)
- [十、模拟数据生成](#十模拟数据生成)
- [十一、项目说明](#十一项目说明)
- [十二、后续改进方向](#十二后续改进方向)

**项目名称：** 拾光书屋  
**项目类型：** 在线图书商城  
**开发框架：** Django  
**数据库：** SQLite  
**开发语言：** Python  
**开发工具：** Visual Studio Code  
**运行环境：** Windows


## 二、项目运行截图

以下为拾光书屋系统的实际运行界面。

### 1. 网站首页

<img width="100%" alt="拾光书屋首页" src="https://github.com/user-attachments/assets/bdc2cea9-e8ee-483d-b130-7eae08900b6b" />

### 2. 图书详情

<img width="100%" alt="图书详情" src="https://github.com/user-attachments/assets/346e0718-1235-42f6-b5cf-a22abab91664" />

### 3. 购物车

<img width="100%" alt="购物车" src="https://github.com/user-attachments/assets/2292658c-0ce2-4c00-b6de-bf27b1b34d89" />

### 4. 我的订单

<img width="100%" alt="我的订单" src="https://github.com/user-attachments/assets/8f12634c-cbcc-4a8e-880b-a299f7c05433" />

### 5. 模拟支付

<img width="100%" alt="模拟支付" src="https://github.com/user-attachments/assets/f5c13667-f2f7-4a09-aab5-dd64a83b44d8" />

### 6. 图书评价

<img width="100%" alt="图书评价" src="https://github.com/user-attachments/assets/3294d393-46a4-4c86-b102-1bb8ce4f0877" />

### 7. Django Admin 后台

<img width="100%" alt="Django Admin 后台" src="https://github.com/user-attachments/assets/ee466950-3620-4c28-9d50-f7f24444e02a" />


## 三、主要功能

### 1. 图书管理
- 图书列表展示与分类浏览
- 根据书名、作者、分类搜索图书
- 图书详情展示
- 图书库存与有货状态显示

### 2. 用户系统
- 用户注册、登录和退出
- 个人中心
- 邮箱、手机号和收货地址维护
- 用户登录状态管理

### 3. 购物车
- 购物车与用户账号绑定
- 数据库存储购物车信息
- 支持增加、减少、删除图书
- 支持直接修改购买数量
- 根据图书库存限制购买数量

### 4. 订单管理
- 提交订单
- 订单与订单明细管理
- 订单状态跟踪
- 我的订单及订单详情
- 取消未付款订单并恢复库存
- 确认收货

### 5. 模拟支付
- 模拟支付成功
- 模拟支付失败
- 模拟取消支付
- 支付结果与订单状态联动

**注意：项目中的支付功能仅用于流程演示，不涉及真实资金交易。**

### 6. 图书评价
- 已完成订单的图书评价
- 图书评分与评论
- 我的评价记录

### 7. 物流与站内消息
- 后台发货管理
- 自动生成演示物流信息
- 发货通知
- 站内消息中心及未读消息提示

### 8. 后台管理与数据分析
- 图书、用户、订单及订单明细管理
- 订单状态管理与发货联动
- 销售统计
- 近期销售趋势
- 图书销量排行榜
- 未付款订单清理

## 四、技术栈

| 技术 | 用途 |
|---|---|
| Python | 后端开发语言 |
| Django | Web 开发框架 |
| SQLite | 数据存储 |
| HTML | 页面结构 |
| CSS | 页面样式 |
| JavaScript | 页面交互 |
| Django Admin | 后台管理 |
| VS Code | 开发工具 |

## 五、开发环境准备与软件安装

如果需要从零开始运行本项目，请先准备以下软件和开发环境。

### 1. 必需软件

| 软件 | 用途 | 下载地址 |
|---|---|---|
| Python 3.13 | Python 开发与运行环境 | https://www.python.org/downloads/ |
| Visual Studio Code | 代码编辑与项目开发 | https://code.visualstudio.com/ |
| Web 浏览器 | 访问和使用网上书店 | https://www.google.com/chrome/ |

### 2. 推荐安装的 VS Code 扩展

在 VS Code 扩展市场搜索并安装：

- Python（Microsoft）：Python 语言支持。
- Pylance（Microsoft）：Python 代码补全与语法分析。

### 3. Python 环境检查

安装 Python 后，打开 CMD 或 PowerShell，执行：

```powershell
python --version
```

检查 pip 是否正常：

```powershell
python -m pip --version
```

如果能够正常显示版本信息，说明 Python 环境已准备完成。

### 4. 数据库说明

本项目使用 SQLite 数据库。

SQLite 已包含在 Python 标准库支持范围内，无需单独安装数据库服务器。

项目提供演示数据库文件 `db.sqlite3`，下载项目后可以直接使用。

### 5. 项目依赖

项目使用 Django 框架及相关 Python 依赖包。

所有依赖均记录在 `requirements.txt` 文件中，可以通过以下命令一次性安装：

```powershell
pip install -r requirements.txt
```

### 6. 运行方式

完成软件安装和项目依赖配置后，即可按照下一章节的本地环境配置步骤创建虚拟环境、安装依赖并启动 Django 项目。

## 六、运行环境

项目开发环境：

- Windows 10 64-bit
- Python 3.13.17
- Django 6.1.4
- SQLite
- Visual Studio Code

## 七、本地环境配置

### 1. 获取项目

```bash
git clone <GitHub仓库地址>
cd OnlineBookstore
```

### 2. 创建虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
```

激活虚拟环境：

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. 安装依赖

```powershell
pip install -r requirements.txt
```

### 4. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
DJANGO_SECRET_KEY=your-secret-key
DJANGO_DEBUG=True
```

请自行生成新的 Django SECRET_KEY，不要使用公开仓库中的真实密钥。

### 5. 数据库初始化

项目提供演示数据库 `db.sqlite3`。正常情况下可以直接使用。

如果需要重新初始化数据库，可以执行：

```powershell
python manage.py migrate
```

### 6. 启动项目

```powershell
python manage.py runserver
```

浏览器访问：

```text
http://127.0.0.1:8000/
```

后台管理入口：

```text
http://127.0.0.1:8000/admin/
```

## 八、演示数据库说明

项目提供 SQLite 演示数据库，方便下载项目后直接体验功能。

数据库包含用户、图书、购物车、订单、订单明细、图书评价及站内消息等业务数据。

### 数据统计

以下数据以仓库发布时的演示数据库为准：

### 数据统计

当前演示数据库包含以下数据：

| 数据类型 | 数量 |
|---|---:|
| 用户账户 | 4 |
| 超级管理员 | 1 |
| 员工账户 | 1 |
| 图书 | 20 |
| 订单 | 108 |
| 订单明细 | 199 |
| 图书评价 | 5 |
| 购物车 | 4 |
| 购物车明细 | 2 |
| 用户个人资料 | 4 |
| 站内消息 | 6 |
| Django 后台操作日志 | 32 |

说明：

- 用户账户共 4 个，其中包含 1 个超级管理员和 1 个员工账户。
- 订单包含真实流程测试数据和模拟演示数据。
- 模拟订单生成脚本已创建 83 笔模拟订单和 168 条模拟订单明细。
- 数据库统计为当前演示数据库的实际记录数，后续操作可能改变数量。
- 模拟支付不涉及真实资金交易。

测试账号和密码：admin 123456; ohters: 1q2w#E$R

项目另提供模拟订单数据生成脚本 `generate_demo_orders.py`。

已生成的模拟数据包括：
- 模拟订单：83 笔
- 模拟订单明细：168 条
- 模拟订单用于后台销售统计和趋势展示

模拟订单不涉及真实支付，也不会在生成过程中真实扣减图书库存。

### 数据安全说明

- 演示数据库仅用于学习和功能展示。
- 请勿在公开演示数据库中存放真实个人信息。
- 不要将 `.env` 文件或真实密钥提交到 GitHub。
- 演示账户密码请在本地自行设置或通过项目提供的管理功能维护。

## 九、项目目录结构

```text
OnlineBookstore/
│
├── bookstore/
│   ├── migrations/          # 数据库迁移文件
│   ├── templates/           # HTML 页面模板
│   ├── admin.py             # 后台管理配置
│   ├── apps.py              # 应用配置
│   ├── context_processors.py
│   ├── models.py            # 数据模型
│   ├── urls.py              # 应用路由
│   ├── views.py             # 业务视图
│   └── tests.py
│
├── config/
│   ├── settings.py          # Django 项目配置
│   ├── urls.py              # 项目路由
│   ├── asgi.py
│   └── wsgi.py
│
├── db.sqlite3               # 演示数据库
├── generate_demo_orders.py  # 模拟订单生成脚本
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 十、模拟数据生成

如需重新生成后台销售统计演示数据，可以执行：

```powershell
python generate_demo_orders.py
```

脚本包含防重复处理逻辑。运行前建议备份数据库。

## 十一、项目说明

本项目是一个本地运行的 Django 在线书店演示系统，目前使用 SQLite 数据库，适合用于学习、课程项目展示和 Django 功能实践。

项目暂未进行生产环境部署，模拟支付不具备真实交易能力。

## 十二、后续改进方向

- 完善自动化测试
- 优化库存并发控制
- 接入真实支付接口
- 完善物流查询
- 生产环境部署
- 数据库迁移至 MySQL 或 PostgreSQL

---

**项目名称：拾光书屋**  
**项目用途：Django 在线书店学习与演示项目**
