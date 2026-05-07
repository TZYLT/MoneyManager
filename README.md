# MoneyManager - 个人记账

基于 Python + PyQt5 的本地个人财务管理桌面应用。

## 功能

- **账户管理**（活期、定期、电子钱包、现金）
- **收支分类管理**（支持层级结构，收入/支出）
- **交易记录**（收入、支出、转账），支持标签
- **周期交易**（每日/每周/每月/每季度/每年，可设间隔倍数）
- **预算设置与进度追踪**（支持周期间结余/超支结转）
- **图表统计**（堆积面积图、盈亏柱状图、趋势折线图、分类饼图、月度热力图），支持按日/周/月切换
- **预计交易**：图表中自动显示未来的周期交易（虚线/半透明）
- **仪表盘概览**：总资产、本月收支、预算进度、账户余额、最近交易
- **快速记账**：侧边栏一键打开记账对话框
- **REST API**：`127.0.0.1:8712` 提供记账与余额查询接口
- **数据导出**（CSV / Excel / PDF）
- **数据库备份**

## 技术栈

| 组件 | 技术 |
|---|---|
| 语言 | Python 3 |
| GUI | PyQt5 |
| 数据库 | SQLite（WAL 模式） |
| 图表 | pyqtgraph + numpy + QPainter |
| 导出 | openpyxl（Excel）、reportlab（PDF）、csv |

## 快速开始

```powershell
pip install -r requirements.txt
python main.py
```

首次运行会自动创建数据库及默认分类数据。

## 项目结构

```
MoneyManager/
├── main.py                  # 入口
├── requirements.txt         # 依赖
├── app/
│   ├── main_window.py       # 主窗口（侧边栏导航 + 快速记账）
│   ├── api_server.py        # REST API 服务 (127.0.0.1:8712)
│   ├── database/            # 数据访问层
│   │   ├── connection.py    #   单例数据库连接
│   │   ├── schema.py        #   DDL 建表 + 初始分类种子
│   │   └── repository.py    #   所有 SQL 查询
│   ├── models/              # 数据模型（dataclass）
│   │   ├── account.py       #   账户
│   │   ├── category.py      #   分类（层级）
│   │   ├── transaction.py   #   交易记录
│   │   ├── recurring.py     #   周期交易
│   │   └── budget.py        #   预算
│   ├── services/            # 业务逻辑层
│   │   ├── transaction_service.py
│   │   ├── recurring_service.py
│   │   ├── budget_service.py   # 含周期结转
│   │   └── stats_service.py
│   ├── ui/                  # 界面层
│   │   ├── pages/           #   6 个主页面
│   │   │   ├── dashboard_page.py   # 仪表盘（含预算卡片）
│   │   │   ├── transaction_page.py # 记账列表
│   │   │   ├── recurring_page.py   # 周期交易
│   │   │   ├── budget_page.py      # 预算（右键删除）
│   │   │   ├── chart_page.py       # 图表（周期/日期对齐按钮）
│   │   │   └── settings_page.py    # 设置（账户/分类/标签管理）
│   │   ├── dialogs/         #   7 个对话框
│   │   │   ├── transaction_dialog.py  # 新增/编辑交易
│   │   │   ├── recurring_dialog.py    # 新增/编辑周期
│   │   │   ├── account_dialog.py
│   │   │   ├── budget_dialog.py
│   │   │   ├── category_dialog.py
│   │   │   ├── tag_dialog.py
│   │   │   └── ledger_dialog.py
│   │   └── charts/          #   5 种图表
│   │       ├── base_chart.py
│   │       ├── stacked_area_chart.py
│   │       ├── profit_loss_chart.py
│   │       ├── trend_chart.py
│   │       ├── pie_chart.py
│   │       └── heatmap_chart.py
│   └── resources/
│       └── styles/main.qss  # 全局样式表
└── data/                    # 运行期数据库（不纳入版本控制）
```

## REST API

应用启动后自动在 `127.0.0.1:8712` 提供以下接口：

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/api/transaction` | 创建交易记录 |
| `GET` | `/api/accounts` | 列出所有账户及余额 |
| `GET` | `/api/balance` | 总资产 + 各账户余额（支持 `?account_id=N` 过滤） |

请求与响应均为 JSON 格式，支持 CORS 跨域访问。
