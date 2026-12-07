"""
demo_data.py — デモ用の架空 Instagram データ

ポートフォリオ閲覧者が Apify トークンなしで動きを試せるよう、Apify の
instagram-hashtag-scraper / instagram-profile-scraper と同じ形の投稿・
プロフィールを生成する。run_search はこれを本物と同じパイプライン
（期間・フォロワー帯・ER・性別/年齢/ナレーション推定・各種絞り込み）に通す。

- アカウントはすべて架空。ユーザー名は必ず "sample." で始まる
- アバター画像は持たない（画面側は頭文字のフォールバック表示になる）
- 同じハッシュタグなら毎回同じ結果になる（シード固定）
"""

import random
import time
import zlib
from datetime import datetime, timedelta, timezone

DEMO_PREFIX = "sample."

_FIRST_F = ["mika", "saki", "aoi", "hina", "nana", "emi", "yui", "mei", "rina", "haru", "kana", "moe", "airi", "sena"]
_FIRST_M = ["yuto", "ren", "kenta", "sora", "riku", "taku", "kai", "shun", "daiki", "sota"]
_TAIL = ["fit", "daily", "gym", "life", "log", "room", "body", "eats", "style", "lab", "tokyo", "home", "run", "move"]
_JP_F = ["みか", "さき", "あおい", "ひな", "なな", "えみ", "ゆい", "めい", "りな", "はる", "かな", "もえ", "あいり", "せな"]
_JP_M = ["ゆうと", "れん", "けんた", "そら", "りく", "たく", "かい", "しゅん", "だいき", "そうた"]
_REGIONS = ["東京", "大阪", "名古屋", "福岡", "札幌", "横浜", "京都", "神戸", ""]

# radar_core.CONTENT_CATEGORIES のキーワードに当たるよう、キャプションの素材を用意
_THEMES = {
    "home_workout": ["宅トレ", "自宅で20分", "home workout", "マットだけでできる"],
    "gym_weights": ["ジム", "スクワット", "ベンチプレス", "デッドリフト", "gym"],
    "diet": ["ダイエット", "減量記録", "-5kg", "体重"],
    "nutrition": ["プロテイン", "高たんぱくレシピ", "食事記録", "meal prep"],
    "yoga_pilates": ["ヨガ", "ピラティス", "ストレッチ", "yoga"],
    "running": ["ランニング", "マラソン", "朝ラン", "running"],
    "bodymake": ["ボディメイク", "くびれ", "美尻", "腹筋"],
}


def is_demo_username(name):
    return str(name or "").startswith(DEMO_PREFIX)


def _rng(*keys):
    return random.Random(zlib.crc32("|".join(str(k) for k in keys).encode("utf-8")))


def _universe(hashtags):
    """ハッシュタグごとに固定の架空アカウント群を作る。"""
    key = ",".join(sorted(h.lower() for h in hashtags)) or "sample"
    r = _rng("universe", key)
    now = datetime.now(timezone.utc)
    people = []
    used = set()
    for i in range(64):
        female = r.random() < 0.62
        first = r.choice(_FIRST_F if female else _FIRST_M)
        jp = (_JP_F if female else _JP_M)[(_FIRST_F if female else _FIRST_M).index(first)]
        name = f"{DEMO_PREFIX}{first}_{r.choice(_TAIL)}{r.randint(10, 99)}"
        if name in used:
            continue
        used.add(name)

        followers = int(10 ** r.uniform(2.9, 5.6))                 # 約 800 〜 40 万
        theme = r.choice(list(_THEMES))
        region = r.choice(_REGIONS)
        age = r.randint(19, 44)
        stale = r.random() < 0.15                                    # 最近投稿していない
        private = r.random() < 0.05
        business = r.random() < 0.45
        email = f"{first}.{r.randint(100, 999)}@example.com" if r.random() < 0.35 else ""
        er = r.uniform(0.4, 7.5)                                     # エンゲージメント率 %
        narrates = r.random() < 0.45
        pr_rate = r.random() * 0.5 if r.random() < 0.6 else 0

        bio_bits = []
        if r.random() < 0.55:
            bio_bits.append(f"{age}歳" if r.random() < 0.5 else f"{age // 10 * 10}代")
        bio_bits.append(("ママ" if female and r.random() < 0.3 else "") + _THEMES[theme][0] + "の記録")
        if region:
            bio_bits.append(region)
        if female and r.random() < 0.4:
            bio_bits.append("女性向け")
        if not female and r.random() < 0.5:
            bio_bits.append(r.choice(["パパ", "男性トレーナー", "社会人男子"]))
        if email:
            bio_bits.append(f"お仕事 {email}")
        elif r.random() < 0.4:
            bio_bits.append("お仕事のご依頼はDMへ")

        last = now - timedelta(days=r.uniform(200, 420) if stale else r.uniform(0, 40))
        posts = []
        for j in range(r.randint(5, 9)):
            ts = last - timedelta(days=j * r.uniform(2, 9))
            is_reel = r.random() < 0.65
            words = r.sample(_THEMES[theme], k=min(2, len(_THEMES[theme])))
            tags = list(hashtags) + [w for w in words if " " not in w]
            pr = r.random() < pr_rate
            caption = f"{' '.join(words)} 今日もがんばった💪 " + " ".join("#" + t for t in tags)
            if pr:
                caption += " #PR #提供"
            post = {
                "shortCode": f"demo{zlib.crc32((name + str(j)).encode()):x}",
                "ownerUsername": name,
                "timestamp": ts.isoformat(),
                "caption": caption,
                "hashtags": tags + (["PR", "提供"] if pr else []),
                "likesCount": max(1, int(followers * er / 100 * r.uniform(0.6, 1.4))),
                "commentsCount": r.randint(0, 60),
                "mentions": [],
                "productType": "clips" if is_reel else "feed",
                "isPaidPartnership": pr and r.random() < 0.5,
            }
            if is_reel:
                post["videoPlayCount"] = int(followers * r.uniform(0.3, 3.5))
                original = r.random() < (0.85 if narrates else 0.15)
                post["musicInfo"] = ({"uses_original_audio": True, "song_name": "Original audio", "artist_name": name}
                                     if original else
                                     {"uses_original_audio": False, "song_name": "Trending track", "artist_name": "Sample Artist"})
            posts.append(post)

        people.append({
            "username": name,
            "fullName": f"{jp}｜{_THEMES[theme][0]}",
            "biography": " / ".join(b for b in bio_bits if b),
            "followersCount": followers,
            "followsCount": r.randint(80, 1500),
            "postsCount": r.randint(40, 900),
            "isBusinessAccount": business,
            "isProfessionalAccount": business or r.random() < 0.3,
            "businessCategoryName": "Fitness" if business else "",
            "publicEmail": email if business else "",
            "verified": followers > 150_000 and r.random() < 0.5,
            "private": private,
            "city": region,
            "profilePicUrl": "",
            "latestPosts": posts,
        })
    return people


def hashtag_posts(hashtags, limit_per_tag=200, delay=True):
    """fetch_hashtag_posts の代わり。_source_hashtags も本物と同じ方法で付ける。"""
    if delay:
        time.sleep(1.0)   # 取得している感じを出す（画面の進捗表示のため）
    tags = [h.lstrip("#").strip() for h in hashtags if str(h).strip()]
    posts = []
    for person in _universe(tags):
        if person["private"]:
            # 非公開でもハッシュタグ投稿は拾える想定。プロフィール段階で落ちる
            posts.append({**person["latestPosts"][0]})
            continue
        posts.extend(dict(p) for p in person["latestPosts"][:2])
    posts = posts[: max(1, limit_per_tag) * max(1, len(tags))]
    for p in posts:
        blob = ((p.get("caption") or "") + " " + " ".join(p.get("hashtags") or [])).lower()
        p["_source_hashtags"] = [t for t in tags if t.lower() in blob] or tags[:1]
    return posts


def profiles(usernames, hashtags=None, progress=None):
    """fetch_profiles の代わり。"""
    by_name = {p["username"]: p for p in _universe(hashtags or [])}
    out = {}
    total = len(usernames)
    for i, u in enumerate(usernames):
        if u in by_name:
            out[u] = by_name[u]
        elif is_demo_username(u):
            # 直接指定モードで、別ハッシュタグのデモ群にいる名前を指定された場合
            out[u] = _universe([u])[0] | {"username": u}
        if progress and (i + 1) % 16 == 0:
            progress(f"profiles:{i + 1}/{total}")
            time.sleep(0.25)
    if progress:
        progress(f"profiles:{len(out)}/{total}")
    return out
