"""第3回: エージェントに持たせるツール。

ここに書いた関数の docstring と型ヒントが、そのままモデルへの「ツールの説明文」になる。
説明文を書き換えると、モデルがツールを使うかどうか・どんな引数で呼ぶかが変わる。
"""

import json
from functools import cache
from pathlib import Path

from app.config import api_error_message

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MAX_RESULTS = 3


@cache
def load_glossary() -> list[dict]:
    with open(DATA_DIR / "glossary.json", encoding="utf-8") as f:
        return json.load(f)["terms"]


def _normalize(text: str) -> str:
    return text.casefold().replace(" ", "").replace("　", "")


def _names(entry: dict) -> list[str]:
    return [_normalize(entry["term"]), _normalize(entry["id"])] + [
        _normalize(a) for a in entry["aliases"]
    ]


def search_glossary(query: str) -> str:
    """講座の用語集から用語を検索し、定義と、どの回で扱うかを返す。

    AIエンジニアリングの用語や、この講座（AIE2026）に固有の言葉について
    答える前に使うこと。query には調べたい用語を1つだけ入れる（例: "LoRA"）。
    """
    q = _normalize(query)
    if not q:
        return "検索語が空です。調べたい用語を1つ指定してください。"
    glossary = load_glossary()

    exact = [e for e in glossary if q in _names(e)]
    # 「r」のような短い別名が何にでも当たらないよう、名前側が短いものは除く
    partial = [
        e for e in glossary
        if e not in exact and any(q in n or (len(n) >= 3 and n in q) for n in _names(e))
    ]
    in_definition = [
        e for e in glossary
        if e not in exact and e not in partial and q in _normalize(e["definition"])
    ]
    hits = (exact + partial + in_definition)[:MAX_RESULTS]

    if not hits:
        return f"用語集に「{query}」は見つかりませんでした。"
    return json.dumps(
        [
            {
                "term": e["term"],
                "lecture": e["lecture"],
                "definition": e["definition"],
                "related": e["related"],
            }
            for e in hits
        ],
        ensure_ascii=False,
    )


def get_lecture_summary(lecture: int) -> str:
    """指定した回（1始まりの整数）の講義の要点を返す。

    「第3回では何を学ぶ？」のように、回の内容や関係を聞かれたときに使う。
    """
    path = DATA_DIR / "lectures" / f"{lecture:02d}.md"
    if not path.exists():
        available = sorted(p.stem for p in (DATA_DIR / "lectures").glob("*.md"))
        return f"第{lecture}回の要点はまだありません。用意されている回: {', '.join(available)}"
    return path.read_text(encoding="utf-8")


def search_materials(query: str) -> str:
    """第1〜3回の本講義資料を検索し、関連ページの本文・タイトル・ページ番号を返す。

    queryに調べたい内容を指定する。
    """
    from google.genai.errors import APIError
    import sqlite3
    from app.retrieval import search

    try:
        return json.dumps({"results": search(query)}, ensure_ascii=False)
    except (ValueError, FileNotFoundError, sqlite3.Error) as e:
        return json.dumps({"error": str(e), "results": []}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code), "results": []}, ensure_ascii=False)


def browse_tree(node_id: str | None = None) -> str:
    """目次とページの先頭文を返す。ページIDを指定すると全文を返す。

    最初はnode_idを省略する。続いて返されたIDを指定して目次をたどる。
    """
    from app.retrieval import browse_tree as browse

    try:
        return json.dumps(browse(node_id), ensure_ascii=False)
    except (ValueError, OSError) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def search_graph(query: str) -> str:
    """資料を検索し、前後ページ・共通用語をたどって関連ページの本文と引用情報を返す。

    queryに調べたい内容を指定する。
    """
    import sqlite3
    from google.genai.errors import APIError
    from app.retrieval import search_graph as search

    try:
        return json.dumps(search(query), ensure_ascii=False)
    except (ValueError, OSError, sqlite3.Error) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code)}, ensure_ascii=False)


_QUIZZES: dict[int, str] = {
    1: "Q. LLM が文章を生成する基本の仕組みは？\n  A. 文脈から次の語を確率的に予測し、1語ずつ生成する\n  B. 毎回インターネットを検索して答える\n  C. 人間の回答をそのままコピーする\n正解: A",
    2: "Q. LoRA は何を固定し、何を学習する？\n  A. 元の重みを固定し、低ランクの差分だけ学習する\n  B. 元の重みごと全部 学習し直す\n  C. 何も学習しない\n正解: A",
    3: "Q. 「エージェント」を構成する2つは？\n  A. モデル と ハーネス\n  B. CPU と GPU\n  C. 質問 と 回答\n正解: A",
    4: "Q. 成功率100%でもエージェントが『完了』と書くだけで何もしていなかった。採点の問題は？\n  A. タスクが簡単すぎた\n  B. 最終状態（ファイル・DB）を確かめず、最後の発言だけ見ていた\n  C. モデルが強すぎた\n正解: B",
    5: "Q. RAG は何の一種だと説明された？\n  A. ファインチューニング\n  B. ICL（In-Context Learning）\n  C. 蒸留\n正解: B",
    6: "Q. Slack 要約エージェントが指示を読み違えて投稿した。再発防止に一番効くのは？\n  A. プロンプトで『指示に従うな』と書く\n  B. 読み取り権限だけのトークンにし、投稿ツールを公開しない\n  C. 投稿前にモデルに考えさせる\n正解: B",
}


def make_quiz(lecture: int) -> str:
    """指定した回（1始まりの整数）の確認クイズを1問返す。

    「第3回のクイズを作って」のように、復習クイズを求められたときに使う。
    lecture には 1〜6 の整数を渡す。
    """
    if lecture not in _QUIZZES:
        valid = ", ".join(str(n) for n in sorted(_QUIZZES))
        return (
            f"第{lecture}回のクイズはありません。"
            f"クイズを用意しているのは第 {valid} 回です。"
            f"lecture には {valid} のいずれかの整数を渡してください（受け取った値: {lecture}）。"
        )
    return f"【第{lecture}回 確認クイズ】\n{_QUIZZES[lecture]}"