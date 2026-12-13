import csv
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

URL = "https://unitrix.net/?w=Breidablik&i=%E3%82%BB%E3%83%AC%E3%82%B9%E3%83%86%E3%82%A3%E3%82%A2%E3%83%AB%E3%83%9E%E3%82%B0%E3%83%8A%E3%83%8B%E3%83%9F%E3%83%86%E3%82%A3"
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
          ),
          "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
      },
  )
  with urlopen(req, timeout=30) as resp:
    raw = resp.read()
  for enc in ("utf-8", "cp932", "euc-jp"):
    try:
      return raw.decode(enc)
    except UnicodeDecodeError:
      continue
  return raw.decode("utf-8", errors="replace")


def extract_price(html: str) -> int | None:
  """
    UnitrixのHTMLから価格（整数）を抽出する関数。
    ※実際のテーブル構造や価格表記に合わせてセレクタや正規表現を調整してください。
    """
  soup = BeautifulSoup(html, "html.parser")

  # 例1: テーブル行や要素からカンマ区切りの数値（例: 123,456,789z や 123,456,789）を抽出する場合
  text = soup.get_text(" ", strip=True)
  match = re.search(r"([0-9]{1,3}(?:,[0-9]{3})+)\s*(?:z|Z|zeny|Zenny)?", text)
  if match:
    return int(match.group(1).replace(",", ""))

  return None


def already_recorded(csv_path: str, target_date: str) -> bool:
  if not os.path.exists(csv_path):
    return False
  for enc in ("utf-8-sig", "utf-8", "cp932"):
    try:
      with open(csv_path, mode="r", encoding=enc, newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
          if row and row[0].strip() == target_date:
            return True
      return False
    except UnicodeDecodeError:
      continue
  return False


def append_price(
    csv_path: str, date_str: str, price: int, note: str = "Unitrix"
) -> None:
  file_exists = os.path.exists(csv_path)
  with open(csv_path, mode="a", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    if not file_exists:
      writer.writerow(["date", "price", "note"])
    writer.writerow([date_str, price, note])


def main() -> None:
  today_jst = datetime.now(JST).strftime("%Y-%m-%d")

  if already_recorded(CSV_PATH, today_jst):
    print(
        f"{today_jst} のデータはすでに {CSV_PATH} に記録済みのためスキップします。"
    )
    return

  try:
    html = fetch_html(URL)
  except HTTPError as e:
    raise RuntimeError(
        f"HTTPエラー（{e.code}）が発生しました。Unitrix側のアクセス制限やURLを確認してください。"
    ) from e
  except URLError as e:
    raise RuntimeError(f"通信エラーが発生しました: {e.reason}") from e

  price = extract_price(html)
  if price is None:
    raise RuntimeError(
        "価格を抽出できませんでした。extract_price() の抽出条件をUnitrixのHTML構造に合わせて調整してください。"
    )

  append_price(CSV_PATH, today_jst, price, note="Unitrix")
  print(f"{today_jst} の価格（{price}）を {CSV_PATH} に追記しました。")


if __name__ == "__main__":
  main()
