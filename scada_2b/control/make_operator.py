# -*- coding: utf-8 -*-
"""원격 조작 서버(cmd_server.py) 로그인 계정 만들기 · 바꾸기 (12-08).
계정 파일은 저장소 밖: 기본 ~/.scada_2b/operators.json (환경 변수 SCADA2B_OPERATORS로 바꿈 — cmd_server.py와 같음).
PIN은 명령줄에 쓰지 않고 물어서 받음(화면에 안 보임). 파일에는 salt와 sha256(salt + PIN)만 남김.

사용: py -3.12 scada_2b/control/make_operator.py <ID> <operator|engineer> [--name 표시 이름]
      py -3.12 scada_2b/control/make_operator.py --list          계정 목록(ID · 이름 · 권한만)
      py -3.12 scada_2b/control/make_operator.py --delete <ID>
  operator = 운전원(시작 · 정지 · 알람 리셋 · 격리 수거), engineer = 관리자(운전원 것 + 랙 LOCK 해제 · 카운터 리셋)
  실행 중인 조작 서버는 로그인할 때마다 파일을 다시 읽으므로 다시 띄우지 않아도 됨
"""
import argparse, getpass, hashlib, json, os, secrets, sys

sys.stdout.reconfigure(encoding="utf-8")
OPS_FILE = os.environ.get("SCADA2B_OPERATORS", os.path.join(os.path.expanduser("~"), ".scada_2b", "operators.json"))


def ask_pin(prompt):
    if sys.stdin.isatty():
        return getpass.getpass(prompt)
    print(prompt, end="", flush=True)          # 시험 · 자동화: 표준 입력으로 받음(명령줄 인자는 쓰지 않음)
    return sys.stdin.readline().rstrip("\r\n")


def load():
    if os.path.exists(OPS_FILE):
        return json.load(open(OPS_FILE, encoding="utf-8"))
    return {"_note": "make_operator.py가 만듦. pin_sha256 = sha256(salt + PIN). 저장소에 올리지 말 것", "operators": {}}


def save(d):
    os.makedirs(os.path.dirname(OPS_FILE), exist_ok=True)
    tmp = OPS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OPS_FILE)


def main():
    ap = argparse.ArgumentParser(description="원격 조작 서버 계정 만들기(PIN은 물어서 받음)")
    ap.add_argument("id", nargs="?")
    ap.add_argument("role", nargs="?", choices=["operator", "engineer"])
    ap.add_argument("--name", default=None)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--delete", metavar="ID")
    a = ap.parse_args()
    d = load()
    ops = d.setdefault("operators", {})
    if a.list:
        print(f"계정 파일: {OPS_FILE}")
        for k, v in ops.items():
            print(f"  {k}  {v.get('name', k)}  {v.get('role', 'operator')}")
        return
    if a.delete:
        if ops.pop(a.delete, None) is None:
            sys.exit(f"없는 ID: {a.delete}")
        save(d)
        print(f"지움: {a.delete} ({OPS_FILE})")
        return
    if not a.id or not a.role:
        ap.error("ID와 권한(operator 또는 engineer)을 주세요")
    if not a.id.isascii() or not a.id.replace("_", "").replace("-", "").isalnum():
        sys.exit("ID는 영문 · 숫자 · - · _ 만")
    pin = ask_pin("PIN(4~12자리 숫자): ")
    if not (pin.isdigit() and 4 <= len(pin) <= 12):
        sys.exit("PIN은 4~12자리 숫자")
    if ask_pin("PIN 한 번 더: ") != pin:
        sys.exit("두 번 입력한 PIN이 다름")
    salt = secrets.token_hex(8)
    ops[a.id] = {"name": a.name or ops.get(a.id, {}).get("name") or a.id, "role": a.role,
                 "salt": salt, "pin_sha256": hashlib.sha256((salt + pin).encode()).hexdigest()}
    save(d)
    print(f"저장: {a.id} ({'관리자' if a.role == 'engineer' else '운전원'}) → {OPS_FILE}")


if __name__ == "__main__":
    main()
