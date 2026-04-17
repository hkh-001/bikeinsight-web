# BikeInsight — 共享单车时空出行可视化系统

BikeInsight 是一个前后端分离的共享单车时空数据分析与可视化平台，支持对历史出行订单、站点分布、OD 流量、实时车况等多维数据进行探索式分析，并内嵌 AI 助手提供智能总结与解释。

## 核心功能

| 模块 | 说明 |
|------|------|
| **数据总览** | 全局 KPI、关键指标趋势、热门站点排行 |
| **时序分析** | 按日/周/月聚合的订单量、时长、用户结构趋势 |
| **空间分布** | 基于 Leaflet 的站点地图与地理热力展示 |
| **OD 流量** | 起点-终点（Origin-Destination）流向分析与可视化 |
| **站点画像** | 单站点的出发/到达量、净流量、高峰时段等深度画像 |
| **实时监控** | 基于 GBFS 标准的站点车辆与桩位实时状态监控（当前为模拟数据驱动） |
| **AI 助手** | 右侧抽屉式 AI 侧边栏，基于当前页面上下文自动生成数据洞察与解释 |

## 技术栈

- **后端**：Python + FastAPI，优先使用 DuckDB 进行高性能分析查询，兼容 pandas 作为降级方案
- **前端**：Vue 3 + TypeScript + Vite，Pinia 状态管理，Vue Router 路由
- **可视化**：ECharts（图表）、Leaflet（地图）
- **UI 组件**：Element Plus
- **数据层**：DuckDB / pandas；原始数据基于 Citi Bike 公开数据集与 GBFS 实时 feed

## 项目结构

```
bikeinsight-web/
├── backend/                # FastAPI 后端
│   ├── app/
│   │   ├── api/routers/    # 业务路由（overview, timeseries, od, station, realtime, ai…）
│   │   ├── ai/             # AI 助手实现（prompt 构建、provider 抽象）
│   │   ├── services/       # 分析服务层
│   │   ├── repositories/   # 数据仓库（DuckDB / pandas）
│   │   ├── realtime/       # 实时数据 provider
│   │   └── core/           # 配置、异常处理、中间件
│   ├── tests/              # 测试
│   └── requirements.txt    # Python 依赖
├── frontend/               # Vue 3 前端
│   ├── src/
│   │   ├── views/          # 页面视图（dashboard, timeseries, spatial, od, station, realtime）
│   │   ├── components/     # 公共组件与图表组件
│   │   ├── api/            # 前端 API 客户端
│   │   ├── stores/         # Pinia 状态（筛选条件、AI 上下文）
│   │   └── router/         # 路由配置
│   └── package.json
├── data/                   # 数据目录
│   ├── raw/                # 原始数据（Citi Bike 行程、GBFS 实时/静态数据）
│   ├── processed/          # 清洗后的 CSV 数据
│   ├── duckdb/             # DuckDB 数据库文件
│   └── staging/            # 中间 staging 数据
└── scripts/                # 数据处理脚本
    ├── ingest/             # 数据下载（历史行程、GBFS 站点/实时）
    ├── clean/              # 数据清洗与采样生成
    ├── aggregate/          # DuckDB 聚合建表
    └── mock/               # 实时数据模拟刷新
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

后端默认监听 `http://localhost:8000`，API 文档可通过 `http://localhost:8000/docs` 访问。

> 后端优先检测 DuckDB 环境；若 DuckDB 未初始化或不可用，将自动降级为 pandas + 样本数据运行。

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器默认运行在 `http://localhost:5173`，并代理请求至后端 `http://localhost:8000`。

### 3. 数据初始化（可选）

如需加载完整的 Citi Bike 历史数据并构建 DuckDB 分析库：

```bash
# 1. 下载原始数据（历史行程 + GBFS 站点信息）
python scripts/ingest/download_citibike_history.py
python scripts/ingest/download_gbfs_station_base.py

# 2. 数据清洗
python scripts/clean/standardize_citibike_202409.py

# 3. 构建 DuckDB 聚合表
python scripts/aggregate/build_duckdb.py
```

执行完成后，`data/duckdb/bikeinsight.duckdb` 将包含以下核心表：

- `trips_clean` — 清洗后的出行订单
- `station_dim` — 站点维度表（含坐标、容量、区域）
- `od_agg` — OD 流量聚合
- `station_daily_profile` — 站点日级画像

## 主要 API 路由

| 路由前缀 | 功能 |
|---------|------|
| `/api/overview` | 总览摘要、KPI 趋势、热点站点 |
| `/api/timeseries` | 时序指标查询 |
| `/api/map-data` | 地图站点与热力数据 |
| `/api/od` | OD 流量矩阵与流向统计 |
| `/api/station` | 单站点画像与详情 |
| `/api/realtime` | 实时站点状态快照 |
| `/api/system` | 系统级配置与元数据 |
| `/api/ai` | AI 助手对话与上下文总结 |

## 注意事项

- **实时数据**：当前版本通过模拟快照驱动，可接入真实 GBFS feed（见 `scripts/ingest/download_gbfs_realtime.py`）。
- **AI 模块**：已搭建基于结构化 prompt 的后端总结逻辑，模型 API 接入可在 `backend/app/ai/providers/` 中扩展。
- **跨域**：后端已配置 CORS，允许 `localhost:5173` 访问，生产部署时请按需调整 `allow_origins`。

## 许可证

MIT
