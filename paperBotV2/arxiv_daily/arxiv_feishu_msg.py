import os
import json
import time
import hashlib
import requests
from datetime import datetime

# 从环境变量获取配置，同时提供默认值
# 支持多个飞书URL，使用逗号分隔
FEISHU_URLS = os.environ.get("FEISHU_URL", "").split(',')
# 去除空字符串和空格
FEISHU_URLS = [url.strip() for url in FEISHU_URLS if url.strip()]
RETURN_PAPERS = int(os.environ.get("RETURN_PAPERS", "30"))
# 精排分数 ≥ PUSH_DETAIL_SCORE 的详细展示，PUSH_MIN_SCORE 到其下 1 分的只列标题，更低的不推送
PUSH_MIN_SCORE = int(os.environ.get("PUSH_MIN_SCORE", "5"))
PUSH_DETAIL_SCORE = int(os.environ.get("PUSH_DETAIL_SCORE", "7"))
# GitHub Pages 上每日网页所在目录，例如 https://<user>.github.io/<repo>/arxiv_daily；为空则不附链接
DAILY_PAGE_BASE_URL = os.environ.get("DAILY_PAGE_BASE_URL", "").strip()
# 如流推送二选一：应用中心机器人的 AppKey/AppSecret，或群自定义机器人的 webhook；都需要群号
RULIU_APP_KEY = os.environ.get("RULIU_APP_KEY", "").strip()
RULIU_APP_SECRET = os.environ.get("RULIU_APP_SECRET", "").strip()
RULIU_WEBHOOK = os.environ.get("RULIU_WEBHOOK", "").strip()
RULIU_GROUP_ID = os.environ.get("RULIU_GROUP_ID", "").strip()
# 只发给个人时填如流用户名（多人用 | 分隔），只支持应用机器人凭证；可与群号同时配置
RULIU_TO_USER = os.environ.get("RULIU_TO_USER", "").strip()
# GitHub Actions 访问不到内网域名 apiin.im.baidu.com，统一走公网域名
RULIU_API_BASE = "https://api.im.baidu.com"
RULIU_PAPERS_PER_MSG = int(os.environ.get("RULIU_PAPERS_PER_MSG", "5"))


def get_latest_json_file(json_dir):
    """获取最新的JSON文件路径
    
    Args:
        json_dir: JSON文件所在目录
    
    Returns:
        str: 最新JSON文件的路径
    """
    try:
        # 获取目录中的所有JSON文件
        json_files = [f for f in os.listdir(json_dir) if f.endswith('.json') and f != 'results.json']
        if not json_files:
            print("未找到JSON文件")
            return None
        
        # 按文件名（日期）排序，获取最新的
        json_files.sort(reverse=True)
        latest_file = json_files[0]
        return os.path.join(json_dir, latest_file)
    except Exception as e:
        print(f"获取最新JSON文件失败: {e}")
        return None


def load_paper_data(file_path):
    """加载并解析论文数据
    
    Args:
        file_path: JSON文件路径
    
    Returns:
        list: 论文数据列表
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 转换为列表并添加arxiv_id字段
        papers = []
        for arxiv_id, paper_info in data.items():
            paper_info['arxiv_id'] = arxiv_id
            papers.append(paper_info)
        
        return papers
    except Exception as e:
        print(f"加载论文数据失败: {e}")
        return []


def build_card(papers):
    """构造内联卡片；原作者的卡片模板 AAqxH62u1uNko 归属其飞书应用，其他机器人无法使用。"""
    date = datetime.now().strftime('%Y-%m-%d')
    elements = []
    for idx, paper in enumerate(papers, 1):
        score = paper.get('rerank_relevance_score')
        score_text = f"{'⭐️' * score} {score}分" if isinstance(score, int) else "N/A"
        if elements:
            elements.append({"tag": "hr"})
        elements.append({
            "tag": "markdown",
            "content": (
                f"**{idx}. [{paper['title']}]({paper['url']})**\n"
                f"{paper.get('translation', '')}\n"
                f"{score_text}\n"
                f"{paper.get('summary', '')}"
            ),
        })
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": f"arXiv 每日论文 · {date}"},
        },
        "elements": elements,
    }


def send_papers_to_feishu(papers, feishu_urls=None):
    # 如果没有指定URL列表，使用默认的FEISHU_URLS
    if feishu_urls is None:
        feishu_urls = FEISHU_URLS

    feishu_urls = [url.strip() for url in feishu_urls if url and url.strip()]

    # 如果没有有效的飞书URL，直接返回
    if not feishu_urls:
        print("⚠️ 没有有效的飞书URL，跳过发送消息")
        return
    
    body = json.dumps(
        {"msg_type": "interactive", "card": build_card(papers)},
        ensure_ascii=False,
    ).encode('utf-8')
    headers = {"Content-Type": "application/json; charset=utf-8"}
    failures = []
    
    # 向每个飞书URL发送消息
    for idx, url in enumerate(feishu_urls):
        send_label = f"[{idx+1}/{len(feishu_urls)}]"
        try:
            ret = requests.post(url=url, data=body, headers=headers, timeout=10)
            print(f"✉️ 飞书推送{send_label}返回状态: {ret.status_code}")
            response_body = ret.text[:500]
            if not ret.ok:
                failures.append(f"{send_label} HTTP失败: {ret.status_code}; body={response_body}")
                continue

            try:
                ret_data = ret.json()
            except ValueError as e:
                failures.append(
                    f"{send_label} 响应不是有效JSON: {e}; "
                    f"HTTP {ret.status_code}; body={response_body}"
                )
                continue

            status_code = ret_data.get("StatusCode", ret_data.get("code"))
            if status_code != 0:
                status_msg = ret_data.get("StatusMessage", ret_data.get("msg", ""))
                failures.append(
                    f"{send_label} 业务失败: code={status_code}, "
                    f"msg={status_msg}; body={response_body}"
                )
                continue
        except requests.RequestException as e:
            failures.append(f"{send_label} 请求失败: {e}")

    if failures:
        for failure in failures:
            print(f"❌ 飞书推送失败: {failure}")
        raise RuntimeError("飞书推送存在失败:\n" + "\n".join(failures))


def ruliu_configured():
    has_app = bool(RULIU_APP_KEY and RULIU_APP_SECRET)
    return bool((RULIU_GROUP_ID and (has_app or RULIU_WEBHOOK)) or (RULIU_TO_USER and has_app))


def get_ruliu_app_token():
    """用应用机器人的 AppKey/AppSecret 换取 app_access_token。"""
    resp = requests.post(
        f"{RULIU_API_BASE}/api/v1/auth/app_access_token",
        json={
            "app_key": RULIU_APP_KEY,
            "app_secret": hashlib.md5(RULIU_APP_SECRET.encode('utf-8')).hexdigest().lower(),
        },
        timeout=10,
    )
    data = resp.json()
    if data.get("code") != "ok":
        raise RuntimeError(f"获取如流 app_access_token 失败: {resp.text[:300]}")
    return data["data"]["app_access_token"]


def post_ruliu_md(content, group_id, token=None):
    """发送一条 MD 群消息；有 token 走应用机器人接口，否则走群 webhook。返回 (成功与否, 响应文本)。"""
    if token:
        payload = {
            "message": {
                "header": {
                    "toid": int(group_id),
                    "totype": "GROUP",
                    "msgtype": "MD",
                    "clientmsgid": int(time.time() * 1000),
                    "role": "robot",
                },
                "body": [{"type": "MD", "content": content}],
            }
        }
        headers = {
            "Authorization": f"Bearer-{token}",
            "Content-Type": "application/json; charset=utf-8",
            "LOGID": str(int(time.time() * 1000000)),
        }
        ret = requests.post(f"{RULIU_API_BASE}/api/v1/robot/msg/groupmsgsend",
                            headers=headers, json=payload, timeout=30)
        ok = ret.ok and ret.json().get("code") == "ok"
    else:
        webhook = RULIU_WEBHOOK.replace("http://apiin.im.baidu.com", RULIU_API_BASE)
        webhook = webhook.replace("http://api.im.baidu.com", RULIU_API_BASE)
        payload = {
            "message": {
                "header": {"toid": [int(group_id)]},
                "body": [{"type": "MD", "content": content}],
            }
        }
        ret = requests.post(webhook, json=payload, timeout=10)
        ok = ret.ok and ret.json().get("errcode") == 0
    return ok, ret.text[:500]


def post_ruliu_user_md(content, to_user, token):
    """用应用机器人给个人发一条 MD 消息，to_user 为如流用户名，多人用 | 分隔。返回 (成功与否, 响应文本)。"""
    headers = {
        "Authorization": f"Bearer-{token}",
        "Content-Type": "application/json; charset=utf-8",
        "LOGID": str(int(time.time() * 1000000)),
    }
    payload = {"touser": to_user, "msgtype": "md", "md": {"content": content}}
    ret = requests.post(f"{RULIU_API_BASE}/api/v1/app/message/send",
                        headers=headers, json=payload, timeout=30)
    ok = ret.ok and ret.json().get("code") == "ok"
    return ok, ret.text[:500]


TIER_ORDER = {'必读': 0, '潜在思路': 1, '可看': 2}


def paper_score(paper):
    score = paper.get('rerank_relevance_score')
    return score if isinstance(score, int) else 0


def paper_tier(paper):
    """新数据用精排写入的 push_tier；旧数据没有该字段时按分数门槛兜底。"""
    if 'push_tier' in paper:
        return paper['push_tier']
    if paper_score(paper) >= PUSH_DETAIL_SCORE:
        return '必读'
    if paper_score(paper) >= PUSH_MIN_SCORE:
        return '可看'
    return ''


def format_detailed(idx, paper):
    arxiv_id = paper.get('arxiv_id', '').split('v')[0]
    meta = [f"【{paper.get('direction') or '其他'}】{paper_score(paper)}分"]
    if 'transferability' in paper:
        meta.append(f"可迁移 {paper['transferability']}")
    if paper.get('potential_score'):
        meta.append(f"潜力 {paper['potential_score']}")
    evidence = ' / '.join(
        v for v in (paper.get('evidence_setting'), paper.get('metric_type')) if v and v != '不明'
    )
    if evidence:
        meta.append(evidence)
    lines = [
        f"**{idx}. {paper.get('translation') or paper['title']}**",
        ' · '.join(meta),
        f"[{paper['title']}]({paper['url']}) · arXiv:{arxiv_id}",
        paper.get('summary', ''),
    ]
    takeaway = paper.get('takeaway', '')
    if takeaway and takeaway != '无直接借鉴':
        lines.append(f"💡 {takeaway}")
    return lines + [""]


def build_ruliu_messages(papers, date=None):
    """必读、潜在思路详细展示，每 RULIU_PAPERS_PER_MSG 篇一条；可看只列标题放最后一条。"""
    date = date or datetime.now().strftime('%Y-%m-%d')
    groups = {tier: [p for p in papers if paper_tier(p) == tier] for tier in TIER_ORDER}
    header = (f"**arXiv 每日论文 · {date}**　必读 {len(groups['必读'])} · "
              f"潜在思路 {len(groups['潜在思路'])} · 可看 {len(groups['可看'])}")

    messages, idx = [], 0
    for tier in ('必读', '潜在思路'):
        tier_papers = groups[tier]
        for start in range(0, len(tier_papers), RULIU_PAPERS_PER_MSG):
            lines = [header, ""] if not messages else []
            if start == 0:
                lines += [f"**▍{tier}**", ""]
            for paper in tier_papers[start:start + RULIU_PAPERS_PER_MSG]:
                idx += 1
                lines += format_detailed(idx, paper)
            messages.append("\n".join(lines).strip())

    tail = [] if messages else [header, ""]
    if groups['可看']:
        tail.append("**▍可看**")
        for paper in groups['可看']:
            tail.append(
                f"- 【{paper.get('direction') or '其他'}】{paper_score(paper)}分 "
                f"[{paper.get('translation') or paper['title']}]({paper['url']})"
            )
    if DAILY_PAGE_BASE_URL:
        page_url = f"{DAILY_PAGE_BASE_URL.rstrip('/')}/arxiv_{date.replace('-', '')}.html"
        tail += ["", f"当天全部论文：[{page_url}]({page_url})"]
    if tail and tail != [header, ""]:
        messages.append("\n".join(tail).strip())
    return messages


def send_papers_to_ruliu(papers, group_id=None):
    """按 RULIU_PAPERS_PER_MSG 篇一条，把论文以 MD 消息发到如流群和/或个人。"""
    group_id = group_id or RULIU_GROUP_ID
    if not ruliu_configured():
        print("⚠️ 如流未配置（需要 RULIU_GROUP_ID 或 RULIU_TO_USER，以及 RULIU_APP_KEY/RULIU_APP_SECRET 或 RULIU_WEBHOOK），跳过如流推送")
        return
    token = get_ruliu_app_token() if RULIU_APP_KEY and RULIU_APP_SECRET else None
    targets = []
    if group_id:
        targets.append((f"群{group_id}", lambda content: post_ruliu_md(content, group_id, token)))
    if RULIU_TO_USER and token:
        targets.append((RULIU_TO_USER, lambda content: post_ruliu_user_md(content, RULIU_TO_USER, token)))

    messages = build_ruliu_messages(papers)
    failures = []
    for msg_idx, content in enumerate(messages):
        for target_name, post in targets:
            label = f"{target_name}[{msg_idx + 1}/{len(messages)}]"
            try:
                ok, body = post(content)
                print(f"✉️ 如流推送{label}返回: {body[:200]}")
                if not ok:
                    failures.append(f"{label} body={body}")
            except (requests.RequestException, ValueError) as e:
                failures.append(f"{label} 请求失败: {e}")

    if failures:
        raise RuntimeError("如流推送存在失败:\n" + "\n".join(failures))


def main():
    """主函数，读取最新论文数据并发送飞书消息"""
    # 获取当前脚本所在目录（paperBotV2/arxiv_daily目录）
    current_dir = os.path.dirname(os.path.abspath(__file__))
    json_dir = os.path.join(current_dir, "data")
    
    # 获取最新的JSON文件
    latest_json_file = get_latest_json_file(json_dir)
    if not latest_json_file:
        print("无法获取最新的JSON文件，程序退出")
        return
    
    # 从文件名中提取日期并检查是否为今天
    latest_file_name = os.path.basename(latest_json_file)
    if latest_file_name.endswith('.json'):
        file_date_str = latest_file_name[:-5]  # 去掉.json后缀
        try:
            # 解析文件名中的日期
            file_date = datetime.strptime(file_date_str, '%Y%m%d')
            # 获取今天的日期（不含时间）
            today = datetime.now().date()
            # 检查文件日期是否为今天
            if file_date.date() != today:
                print(f"⚠️ 最新文件的日期 {file_date.date()} 不是今天 {today}，避免重复发送，程序退出")
                return
        except ValueError:
            print(f"⚠️ 无法从文件名 {latest_file_name} 中解析日期，继续处理")
    
    # 加载论文数据
    papers = load_paper_data(latest_json_file)
    if not papers:
        print("未加载到论文数据，程序退出")
        return
    
    # 按精排分数排序，只推送达到门槛的论文
    papers_with_score = [p for p in papers if p.get('is_fine_ranked', False) and paper_tier(p)]
    papers_with_score.sort(key=lambda p: (TIER_ORDER[paper_tier(p)], -paper_score(p)))
    selected_papers = papers_with_score[:RETURN_PAPERS]
    
    if not FEISHU_URLS and not ruliu_configured():
        print("⚠️ 飞书 FEISHU_URL 和如流都未配置，无法推送")
        return

    if not selected_papers:
        print("⚠️ 没有符合条件的论文可以发送")
        return

    print(f"📤 准备推送 {len(selected_papers)} 篇论文...")
    errors = []
    for name, sender in (("飞书", send_papers_to_feishu), ("如流", send_papers_to_ruliu)):
        try:
            sender(selected_papers)
        except RuntimeError as e:
            errors.append(f"{name}: {e}")
    if errors:
        raise RuntimeError("\n".join(errors))
    print("✅ 消息推送完成！")


if __name__ == "__main__":
    main()
