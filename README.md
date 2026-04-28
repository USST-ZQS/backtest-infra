# Crypto Backtrader Lab

本项目是一个基于 Backtrader 的本地中文加密货币量化研究工作台，目标市场包括 Binance、OKX、Bybit、Hyperliquid 等统一格式历史数据。当前阶段只做本地研究、回测、参数优化、Walk-forward 样本外验证、交易复盘和可视化，不包含自动下单，不连接实盘 API，不保存任何 API Key。

第二版重点增强：

- Streamlit 全中文界面、统一主题、指标卡片和中文报告中心。
- 数据上传、字段自动映射、标准 Parquet 保存和数据质量评分。
- K 线连续性、OHLC 合法性、异常收益、资金费率、持仓量校验。
- 策略参数 schema，前端根据策略动态生成参数输入框。
- 新增布林带均值回归、ATR 趋势突破、多币种动量轮动策略。
- 订单级手续费、估算滑点成本、换手金额、持仓时间占比。
- 资金费率结算、杠杆、保证金和强平风险的研究型近似模拟。
- JSONL 回测任务注册表，首页和报告中心可读取历史任务。

## 为什么选择 Backtrader

Backtrader 的核心优势是成熟、轻量、可扩展，适合快速验证策略、组合多个 data feed、接入 analyzer、封装 broker/commission/slippage。它已经不再活跃维护，因此本项目将 Backtrader 官方源码放在 `third_party/backtrader`，优先通过 wrapper、adapter、requirements pinning 解决 Python 3.10+/pandas/matplotlib 兼容问题，避免大规模修改核心源码。

## 安装

```bash
cd crypto_backtrader_lab
bash scripts/clone_backtrader.sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` 使用 `-e ./third_party/backtrader`，因此请先运行 `scripts/clone_backtrader.sh`。如果你更想使用 PyPI 版本，也可以把该行改成 `backtrader`，但推荐保留本地源码，便于兼容性排查。

## 快速开始

生成可复现的 BTCUSDT 小样本：

```bash
python3 scripts/generate_sample_data.py
```

运行单策略回测：

```bash
python3 scripts/run_backtest.py \
  --strategy sma_cross \
  --exchange binance \
  --market futures_um \
  --symbol BTCUSDT \
  --interval 1h \
  --start 2023-01-01 \
  --end 2023-03-01 \
  --cash 100000 \
  --commission 0.0005 \
  --slippage 0.0002 \
  --fast-period 20 \
  --slow-period 60
```

运行参数优化：

```bash
python3 scripts/run_optimization.py \
  --strategy sma_cross \
  --symbol BTCUSDT \
  --interval 1h \
  --start 2023-01-01 \
  --end 2023-03-01 \
  --fast-periods 5 10 20 30 \
  --slow-periods 50 100 150 200
```

启动 Dashboard：

```bash
streamlit run dashboard/app.py
```

如果需要使用 Excel 上传功能，`requirements.txt` 中的 `openpyxl` 会被安装，用于 `xlsx/xls` 文件读取。

## 数据目录结构

项目读取如下 partition-style parquet 路径：

```text
data/processed/
└── exchange=binance/
    └── market=futures_um/
        └── symbol=BTCUSDT/
            └── interval=1h/
                └── dataset.parquet
```

至少需要字段：

```text
datetime, open, high, low, close, volume
```

推荐字段：

```text
quote_volume
trade_count
taker_buy_base_volume
taker_buy_quote_volume
funding_rate
open_interest
open_interest_value
mark_price
index_price
basis
basis_rate
return_1
return_5
return_20
volatility_20
volume_ma_20
```

数据要求：

- `datetime` 统一按 UTC 解析。
- `open/high/low/close/volume` 自动转为 float。
- 自动按 `datetime` 升序排序。
- 自动去重，保留最后一条重复时间戳。
- 自动检查缺失字段和缺失值。
- 支持 `start_date/end_date` 截取。
- 支持多 symbol 同时加载。
- 支持 `1m/5m/15m/1h/4h/1d` 等 interval。
- 缺少 funding/open interest 等扩展字段时自动降级运行。

也可以在 Dashboard 的 **数据导入** 页面上传 CSV、Excel 或 Parquet。系统会自动识别常见字段名，例如：

- `timestamp/time/open_time/date` -> `datetime`
- `o/open/Open` -> `open`
- `h/high/High` -> `high`
- `l/low/Low` -> `low`
- `c/close/Close` -> `close`
- `v/volume/Volume` -> `volume`
- `fundingRate/openInterest/markPrice/indexPrice` 等衍生品字段会映射到统一字段名。

导入后会保存到标准路径：

```text
data/processed/exchange=<exchange>/market=<market>/symbol=<symbol>/interval=<interval>/dataset.parquet
```

## 自定义 DataFeed

`src/datafeed/crypto_pandas_feed.py` 实现了 `CryptoPandasData`，继承 `backtrader.feeds.PandasData`，策略内可直接访问：

```python
self.data.funding_rate[0]
self.data.open_interest[0]
self.data.basis_rate[0]
self.data.volatility_20[0]
```

## 已实现策略

- `sma_cross`: 短均线上穿长均线买入，下穿卖出。
- `rsi_mean_reversion`: RSI 低于 oversold 买入，高于 overbought 卖出。
- `breakout`: close 突破过去 N 根最高价买入，跌破过去 N 根低点退出。
- `funding_filter`: SMA 信号叠加 funding rate 过滤。
- `multi_factor`: 基于 return、volatility、volume、funding、open interest、basis 的综合打分。
- `bollinger_mean_reversion`: 布林带均值回归。
- `atr_trend_breakout`: ATR 趋势突破。
- `crypto_rotation`: 多币种动量轮动，支持 Top N、资金费率过滤和 BTC 趋势过滤。

所有策略继承 `BaseStrategy`，统一处理日志、订单记录、交易记录、资金曲线、资金费率记录、强平记录和风控接口。每个策略都提供 `PARAM_SCHEMA`，Dashboard 会根据 schema 自动生成参数输入框。

## 回测引擎

`BacktestRunner` 位于 `src/engine/cerebro_runner.py`，支持：

- 初始资金、手续费、滑点配置。
- 单币种和多币种回测。
- 策略参数与风控参数传入。
- 自动解析 analyzer 指标。
- 自动生成 equity curve、drawdown curve 和 buy-and-hold benchmark。
- 自动导出 HTML、CSV、Parquet 报告到 `reports_output/`。
- 自动写入 `reports_output/run_registry.jsonl`，记录成功和失败任务。
- 支持 `slippage_mode`、`leverage`、`margin_mode`、`liquidation_enabled` 等研究参数。

## 手续费、滑点和风控

手续费模型位于 `src/engine/commission.py`：

- 默认 taker fee: `0.0005`
- 默认 maker fee: `0.0002`
- 可在 `config/default.yaml` 按交易所/市场配置。

滑点模型位于 `src/engine/slippage.py`：

- 固定百分比滑点。
- volatility adjusted slippage。
- volume impact 粗略冲击成本。
- composite 组合滑点模型。

订单记录会包含：

```text
theoretical_price, executed_price, slippage_pct, slippage_cost,
fee, notional, liquidity_type, order_type
```

永续合约近似模块位于 `src/engine/perpetual.py`：

- position notional
- initial margin
- maintenance margin
- unrealized pnl
- liquidation price
- funding payment

Backtrader 原生不是永续合约保证金账户引擎，因此资金费率、杠杆、保证金和强平均为研究型近似模拟。资金费率在含 `funding_rate` 字段且市场配置有 `funding_interval_hours` 时结算，并进入 `funding_cost/funding_income/net_funding` 指标。

风控模块位于 `src/engine/risk_manager.py`，下单前检查：

- 单笔最大仓位比例。
- 总仓位最大比例。
- 最大杠杆。
- 最大回撤熔断。
- 单日最大亏损熔断。
- 连续亏损次数熔断。
- 最小下单间隔。
- 是否允许做空、加仓、反手。
- 止损、止盈、移动止损。
- 单币最大敞口、最大名义本金。
- 最大资金费率绝对值、日换手限制、日交易次数限制。
- 亏损后冷却 bar。

## 分析指标

收益指标：

- total_return
- annual_return
- CAGR
- daily_return_mean
- daily_return_std

风险指标：

- max_drawdown
- max_drawdown_duration
- volatility
- downside_volatility
- VaR 95%
- CVaR 95%

风险调整收益：

- Sharpe Ratio
- Sortino Ratio
- Calmar Ratio

交易和执行指标：

- total_trades
- win_rate
- profit_factor
- average_win
- average_loss
- payoff_ratio
- expectancy
- average_holding_period
- max_consecutive_wins
- max_consecutive_losses
- total_commission
- estimated_slippage_cost
- turnover
- exposure_time
- funding_cost
- funding_income
- net_funding
- liquidation_count
- max_leverage_used

## 可视化

Plotly 图表位于 `src/visualization/`，包含：

- K线图和交易标记。
- equity curve。
- drawdown curve。
- daily returns histogram。
- monthly returns heatmap。
- rolling Sharpe。
- rolling volatility。
- underwater plot。
- trade PnL distribution。
- win/loss streak chart。
- strategy/symbol comparison。
- parameter heatmap。
- funding/open_interest/basis 与收益关系图。
- 指标 summary table。

## Streamlit Dashboard

入口：

```bash
streamlit run dashboard/app.py
```

页面：

- `数据导入`: 上传 CSV、Excel、Parquet，自动映射字段并保存为标准数据集。
- `数据中心`: 数据质量评分、缺失 K 线、异常 K 线、字段列表、K 线图、funding/OI/basis。
- `单策略回测`: 策略、symbol、周期、时间、手续费、滑点、杠杆、风控和动态参数 schema。
- `策略对比`: 多策略、多币种组合的资金曲线和指标排名。
- `参数优化`: 普通网格搜索和 Walk-forward 样本外验证。
- `交易复盘`: 交易明细、订单成本、资金费率、强平记录、盈亏分布。
- `报告中心`: 从 registry 读取历史任务，展示中文摘要并下载 HTML/CSV/Parquet/JSON。

## 如何读取自己的 Binance Parquet 数据

把文件放到：

```text
data/processed/exchange=binance/market=futures_um/symbol=BTCUSDT/interval=1h/dataset.parquet
```

然后运行：

```bash
python3 scripts/run_backtest.py --strategy sma_cross --symbol BTCUSDT --interval 1h --start 2023-01-01 --end 2026-04-27
```

如果你的字段名与统一格式不一致，可以先用 Dashboard 的“数据导入”页面自动映射并保存。第一版重点支持 Binance 统一格式，第二版对 OKX、Bybit、Hyperliquid 只要求落成相同字段即可读取。

## 如何新增策略

1. 在 `src/strategies/` 新增文件，例如 `ema_trend.py`。
2. 继承 `BaseStrategy`。
3. 在 `next()` 开头调用 `self.record_bar()`。
4. 用 `self.safe_target_percent(data, target_pct)` 下目标仓位。
5. 定义 `PARAM_SCHEMA`，让前端自动生成中文参数输入框。
6. 在 `src/strategies/__init__.py` 的 `STRATEGY_REGISTRY` 注册策略名。

示例：

```python
class MyStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(...)
    params = BaseStrategy.params + (("period", 20),)

    def next(self):
        self.record_bar()
        for data in self.datas:
            if data.close[0] > data.close[-1]:
                self.safe_target_percent(data, self.p.stake_pct)
```

## 如何新增交易所数据

只要保持统一 parquet schema 和 partition 路径：

```text
exchange=<exchange>/market=<market>/symbol=<symbol>/interval=<interval>/dataset.parquet
```

即可通过 `ParquetDataLoader` 读取。交易所字段差异建议在独立的数据清洗层处理，保持回测系统只面向统一研究格式。

交易所费率、资金费率结算间隔、默认杠杆、最大杠杆和维持保证金率配置在：

```text
config/exchanges.yaml
```

支持的市场类型包括：

```text
spot, futures_um, futures_cm, perp, delivery
```

## 如何新增 Analyzer

在 `src/analyzers/` 新增函数或 Backtrader analyzer wrapper，然后在 `BacktestRunner.run()` 中合并到 `metrics`。如果 analyzer 依赖交易明细，优先从 `BaseStrategy.trade_records` 派生，便于导出和 Dashboard 复用。

## 如何解释回测结果

- `total_return`: 整段回测收益。
- `CAGR`: 按自然日年化后的复合收益。
- `max_drawdown`: 资金曲线相对历史高点的最大回撤，负数越大风险越高。
- `Sharpe Ratio`: 日收益均值相对波动的年化比值。
- `Sortino Ratio`: 只惩罚下行波动的风险调整收益。
- `Calmar Ratio`: CAGR / 最大回撤绝对值。
- `win_rate`: 闭合交易胜率。
- `profit_factor`: 总盈利 / 总亏损绝对值。
- `estimated_slippage_cost`: 基于 Backtrader 成交价和研究型滑点模型估算，不等于真实订单簿冲击。
- `funding_cost/net_funding`: 基于 bar 数据中的 `funding_rate` 和持仓名义金额估算。
- `liquidation_count`: 启用强平近似模拟后触发的强平次数。

样例数据是模拟数据，只用于验证系统能跑通，不代表任何真实市场结论。

## Backtrader 兼容性说明

Backtrader 官方源码长期未活跃维护，常见风险包括新版 matplotlib 绘图、pandas datetime/tz 处理差异。本项目的处理方式：

- 优先把 Backtrader 作为 `third_party/backtrader` editable dependency。
- DataFrame 公开层保持 UTC，传给 Backtrader 时使用 tz-naive UTC index，提高兼容性。
- Plotly/Streamlit 负责可视化，不依赖 Backtrader 内置 matplotlib plot。
- 暂不修改 Backtrader 核心源码；如果未来遇到 Python 3.12+ 兼容问题，优先在 adapter 层处理或 pin 依赖版本。

## 测试

```bash
pytest
```

覆盖范围：

- Parquet 读取。
- `CryptoPandasData` 扩展字段。
- SMA/RSI 策略运行。
- analyzer 指标输出。
- report 生成。
- Dashboard 依赖导入。
- 缺失扩展字段时降级运行。
- 数据上传和字段映射。
- K 线连续性、OHLC 异常、缺失 bar。
- 永续合约资金费率、保证金和强平价格计算。
- 滑点成本计算。
- 策略参数 schema。
- Walk-forward 切分。
- turnover、exposure_time、slippage_cost 指标。

## 项目结构

```text
crypto_backtrader_lab/
├── config/
├── data/
├── third_party/backtrader/
├── src/
├── dashboard/
│   ├── assets/style.css
│   └── pages/0_Data_Import.py
├── notebooks/
├── tests/
├── scripts/
└── reports_output/
```

## 注意事项

本项目只用于研究和回测，不构成投资建议。当前版本不做自动下单，不连接实盘 API，不保存 API Key。回测结果依赖数据质量、手续费/滑点假设、资金费率假设、杠杆/保证金近似模型和策略参数，请不要把样例结果当作真实交易依据。

本地环境文件不应纳入版本管理或压缩包，包括：

```text
.venv/
venv/
.idea/
__MACOSX/
.DS_Store
__pycache__/
.pytest_cache/
```

这些路径已写入 `.gitignore`。如果需要交付源码包，建议只打包代码、配置、脚本、README 和必要样例数据，不打包虚拟环境和 IDE 配置。
