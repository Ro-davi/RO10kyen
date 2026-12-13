import csv
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

URL = "https://rotool.gungho.jp/item/490977/0/"
CSV_PATH = "prices.csv"
JST = timezone(timedelta(hours=9))


def fetch_html(url: str) -> str:
    req = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        },
    )
    with urlopen(req, timeout=30) as resp:
        raw = resp.read()
    # 文字化けを防ぐためUTF-8優先でデコード（失敗時はCP932等にフォールバック）
    for enc in ("utf-8", "cp932", "euc-jp"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def extract_price(html: str) -> int | None:
    """
    HTMLから価格（整数）を抽出する関数。
    ※rotool.gungho.jp の実際のDOM構造・表記に合わせてセレクタや正規表現を調整してください。
    """
    soup = BeautifulSoup(html, "html.parser")

    # 例1: ページ内のテキストから「123,456,789z」や「123,456,789 Zenny」のような表記を探す場合
    text = soup.get_text(" ", strip=True)
    match = re.search(r"([0-9]{1,3}(?:,[0-9]{3})+)\s*(?:z|zeny|Z|Zenny)", text)
    if match:
        return int(match.group(1).replace(",", ""))

    # 例2: 特定のtableや要素から抽出したい場合は以下のように記述します
    # row = soup.select_one("table tr")
    # if row: ...

    return None


def already_recorded(csv_path: str, target_date: str) -> bool:
  if not os.path.exists(csv_path):
    return False
  for enc in ("utf-8-sig", "utf-8", "cp932"):
    try:
      with open(
          csv_path, mode="r", encoding=enc, newline=""
      ) as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
          if row and row[0].strip() == target_date:
            return True
      return False
    except UnicodeDecodeError:
      continue
  return False


def append_price(csv_path: str, date_str: str, price: int, note: str = "自動取得") -> None:
  file_exists = os.path.exists(csv_path)
  with open(csv_path, mode="a", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    if not file_exists:
      writer.writerow(["date", "price", "note"])
    writer.writerow([date_str, price, note])


def main() -> None:
    today_jst = datetime.now(JST).strftime("%Y-%m-%d")

    if already_recorded(CSV_PATH, today_jst):
        print(f"{today_jst} のデータはすでに {CSV_PATH} に記録済みのためスキップします。")
        return

    html = fetch_html(URL)
    price = extract_price(html)

    if price is None:
        raise RuntimeError(
            "価格を抽出できませんでした。extract_price() の抽出条件をページのHTML構造に合わせて調整してください。"
        )

    append_price(CSV_PATH, today_jst, price)
    print(f"{today_jst} の価格（{price}）を {CSV_PATH} に追記しました。")


if __name__ == "__main__":
    main()
