import os, requests
import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime

PUSHPLUS_TOKEN = os.environ.get("PUSHPLUS_TOKEN")
HOLDINGS = ["006213", "001628", "001423", "008586"]

def get_index_snapshot():
    try:
        df = ak.stock_zh_index_daily_em(symbol="sh000300")
        df = df.tail(20)
        last = df.iloc[-1]
        return {"沪深300收盘": round(float(last["close"]), 2), "日期": str(last["date"])}
    except Exception as e:
        return {"沪深300": "获取失败", "原因": str(e)[:80]}

def get_fund_snapshot(code):
    try:
        df = ak.fund_value_hist_em(symbol=code)
        if df is None or len(df) < 30:
            return {"code": code, "状态": "数据不足"}
        df = df.tail(120)
        ret = df["单位净值"].pct_change().dropna()
        ann_vol = ret.std() * np.sqrt(244)
        ann_ret = (1 + ret.mean()) ** 244 - 1
        sharpe = (ann_ret - 0.02) / ann_vol if ann_vol > 0 else 0
        cum = (1 + ret).cumprod()
        dd = (cum - cum.cummax()) / cum.cummax()
        return {
            "code": code,
            "近120日收益%": round((df["单位净值"].iloc[-1]/df["单位净值"].iloc[0]-1)*100, 2),
            "最大回撤%": round(dd.min()*100, 2),
            "夏普": round(sharpe, 2),
            "最新净值日": str(df["净值日期"].iloc[-1]),
        }
    except Exception as e:
        return {"code": code, "状态": f"失败:{str(e)[:50]}"}

def push(title, content):
    if not PUSHPLUS_TOKEN:
        print("未配置 PUSHPLUS_TOKEN")
        return
    requests.post("https://www.pushplus.plus/send", json={
        "token": PUSHPLUS_TOKEN, "title": title, "content": content, "template": "markdown"
    }, timeout=15)

if __name__ == "__main__":
    idx = get_index_snapshot()
    rows = [get_fund_snapshot(c) for c in HOLDINGS]
    lines = [
        f"# 基金监控日报 {datetime.now().strftime('%Y-%m-%d')}",
        f"\n## 市场快照\n- 沪深300：{idx}",
        "\n## 持仓观察（不构成投资建议）",
        "| 代码 | 近120日收益% | 最大回撤% | 夏普 | 最新净值日 | 状态 |",
        "|---|---|---|---|---|---|"
    ]
    for r in rows:
        lines.append(
            f"| {r.get('code')} | {r.get('近120日收益%','-')} | {r.get('最大回撤%','-')} | {r.get('夏普','-')} | {r.get('最新净值日','-')} | {r.get('状态','正常')} |"
        )
    lines.append("\n> 以上为基于历史数据的量化监控结果，不构成投资建议。基金过往业绩不预示未来表现。")
    push(f"基金监控日报 {datetime.now().strftime('%Y-%m-%d')}", "\n".join(lines))
