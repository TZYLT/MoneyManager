# MoneyManager - 个人记账

基于 Python + PyQt5 的本地个人财务管理桌面应用。

## 功能

- 账本管理
- 账户管理（活期、定期、电子钱包、现金）
- 收支分类管理（支持层级结构）
- 交易记录（收入、支出、转账）
- 周期交易（每日/每周/每月/每季度/每年）
- 预算设置与进度追踪
- 图表统计（堆叠面积图、柱状图、趋势图、饼图、热力图）
- 数据导出（CSV / Excel / PDF）
- 数据库备份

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
│   ├── main_window.py       # 主窗口
│   ├── database/            # 数据访问层（连接、建表、SQL）
│   ├── models/              # 数据模型（dataclass）
│   ├── services/            # 业务逻辑层
│   ├── ui/                  # 界面层（页面、对话框、图表）
│   └── resources/           # 静态资源（QSS 样式）
└── data/                    # 运行期数据库（不纳入版本控制）
```
