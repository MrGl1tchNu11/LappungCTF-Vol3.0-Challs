#!/usr/bin/env python3
import json
import os
import zlib
from dotenv import load_dotenv
from hashlib import sha256
from math import gcd
from secrets import choice, token_bytes

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from Crypto.Util.number import bytes_to_long, getPrime

load_dotenv()

指数 = 65537
鍵の数 = int(os.environ.get("NUM_KEYS", "12"))
RSAビット = int(os.environ.get("RSA_BITS", "1024"))
素数ビット = RSAビット // 2

ドメインGCM鍵 = "暗号汁::v1::AES-GCM::鍵".encode('utf-8')
ドメインCBC鍵  = "暗号汁::v1::AES-CBC::鍵".encode('utf-8')
ドメインGCMノンス = "暗号汁::v1::AES-GCM::ノンス".encode('utf-8')

def ロード_フラグ():
    try:
        フラグ = os.environ.get("GZCTF_FLAG")
        if フラグ is None:
            raise EnvironmentError("エンバイロメント・フラグ・ノット・ファウンド")
        return フラグ.encode()
    except EnvironmentError:
        print("エンバイロメント・フラグ・ノット・ファウンド")
        exit()

def デライブ(シード: bytes):
    GCM鍵 = sha256(シード + ドメインGCM鍵).digest()[:16]
    CBC鍵 = sha256(シード + ドメインCBC鍵 ).digest()[:16]
    GCMノンス = sha256(シード + ドメインGCMノンス).digest()[:12]
    return GCM鍵, CBC鍵, GCMノンス

def 新規素数生成(ビット長: int, 使用済み集合: set[int]):
    while True:
        素数 = getPrime(ビット長)
        if 素数 not in 使用済み集合 and gcd(素数 - 1, 指数) == 1:
            使用済み集合.add(素数)
            return 素数
        
def 暗号化(フラグ: bytes):
    import random
    
    if 鍵の数 < 4:
        raise ValueError("鍵の数は4以上でなければなりません")
    if RSAビット < 512 or RSAビット % 2 != 0:
        raise ValueError("RSAビットは512以上の偶数でなければなりません")

    既定の素数 = set()
    共通の素数 = 新規素数生成(素数ビット, 既定の素数)

    インデックスA, インデックスB = sorted(random.sample(range(鍵の数), 2))
    対象のインデックス = choice([インデックスA, インデックスB])

    法 = {}
    for i in range(鍵の数):
        if i in (インデックスA, インデックスB):
            素数q = 新規素数生成(素数ビット, 既定の素数)
            変数のn = 共通の素数 * 素数q
        else:
            素数p = 新規素数生成(素数ビット, 既定の素数)
            素数q = 新規素数生成(素数ビット, 既定の素数)
            変数のn = 素数p * 素数q
        法[f"鍵_{i:02d}"] = 変数のn

    シード = token_bytes(32)
    対象の鍵ID = f"鍵_{対象のインデックス:02d}"
    対象の法 = 法[対象の鍵ID]
    RSA暗号データ = pow(bytes_to_long(シード), 指数, 対象の法)

    GCM鍵, CBC鍵, GCMナンス = デライブ(シード)

    CBCの初期化ベクトル = token_bytes(16)
    内部暗号文 = AES.new(CBC鍵, AES.MODE_CBC, CBCの初期化ベクトル).encrypt(pad(フラグ, 16))

    メタデータ生データ = (
        b"ASV1|FILE=flag.txt|MODE=CBC|PAD=PKCS7|IV="
        + CBCの初期化ベクトル.hex().encode()
        + b"|NOTE=w0w_1t5_j4p4n3se_crypt0_m4n"
    )
    圧縮済みメタデータ = zlib.compress(メタデータ生データ)

    追加認証データ = token_bytes(16)
    GCMモード = AES.new(GCM鍵, AES.MODE_GCM, nonce=GCMナンス)
    GCMモード.update(追加認証データ)
    メタデータ暗号文, メタデータ認証タグ = GCMモード.encrypt_and_digest(圧縮済みメタデータ)

    公開データ = {
        "指数": hex(指数),
        "法": {k: hex(v) for k, v in 法.items()},
    }
    公開データ["対象の鍵ID"] = 対象の鍵ID

    保管庫データ = {
        "RSA暗号データ": hex(RSA暗号データ),
        "追加認証データ": 追加認証データ.hex(),
        "メタデータ暗号文": メタデータ暗号文.hex(),
        "メタデータ認証タグ": メタデータ認証タグ.hex(),
        "内部暗号文": 内部暗号文.hex(),
        "備考": [
            "メタデータは認証済みです",
            "鍵は決定論的に生成されています",
            "ストレージ容量が非常に高価なため、ナンスは保存されていません",
        ],
    }

    return {
        "公開データ": 公開データ,
        "保管庫データ": 保管庫データ,
        "フラグ": フラグ.decode(errors="replace"),
    }
    
def main():
    フラグ = ロード_フラグ()
    try:
        インスタンス = 暗号化(フラグ)
    except Exception as exc:
        print(f"サービス設定エラー: {exc}")
        return
    
    print("""
======================================
||                                  ||
||         【 暗号化システム 】        ||
||                                  ||
======================================
安全なフラグ保管庫へようこそ。
""")

    while True:
        print("""メニュー:
1. 公開RSA法（モジュラス）の取得
2. 保管庫データの取得
3. メタデータフォーマットのヒント
4. フラグの送信
5. 終了
> """, end="")
        選択 = input().strip()
        
        match 選択:
            case "1":
                print(json.dumps(インスタンス["公開データ"], indent=2, ensure_ascii=False, sort_keys=True) + "\n")
            case "2":
                print(json.dumps(インスタンス["保管庫データ"], indent=2, ensure_ascii=False, sort_keys=True) + "\n")
            case "3":
                print("メタデータのヒントは無効化されています。残念ですが、設定変更は可能です。\n")
            case "4":
                print("フラグ入力> ", end="")
                送信値 = input().strip()
                if 送信値 == インスタンス["フラグ"]:
                    print("正解です！\n")
                    return
                print("不正解です！\n")
            case "5" | "q" | "quit" | "exit":
                print("さようなら\n")
                exit()
            case _:
                print("無効なメニュー選択です\n")
            
if __name__ == "__main__":
    main()