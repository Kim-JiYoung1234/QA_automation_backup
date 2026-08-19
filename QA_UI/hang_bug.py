"""
hang_debug.py
==============
목적: fault_injector로 suspend했을 때
  1) win32gui.IsHungAppWindow가 실제로 True로 바뀌는지
  2) 지금 찾은 pid가 GameQA 세션이 감시 중인 pid랑 같은지
직접 눈으로 확인하는 진단용 스크립트.

결과 해석:
  - 창이 2개 이상 잡힘           → 원인 거의 확정. 딴 프로세스를 얼린 것.
  - IsHungAppWindow가 True로 안 바뀜 → Windows API 자체 문제 (드묾, 그래도 확인은 필요)
  - pid도 하나고 True로도 바뀌는데 UI엔 안 뜬다 → 그 다음 단계(라이브 연결) 문제
"""
import time
import win32gui
import win32process
import psutil

TARGET_TITLE = "Maze Trials"


def find_all_matches(title_substring):
    """제목에 title_substring이 들어간, '화면에 보이는' 창을 전부 찾는다.
    정상이라면 결과가 딱 1개여야 한다."""
    match = title_substring.lower()
    found = []

    def callback(hwnd, _):
        # 안 보이는 창(백그라운드)은 애초에 fault_injector.py도
        # GamingAI도 둘 다 걸러내므로 여기서도 똑같이 거른다
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if match in title.lower():
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            found.append((hwnd, pid, title))

    win32gui.EnumWindows(callback, None)
    return found


matches = find_all_matches(TARGET_TITLE)
print(f"'{TARGET_TITLE}' 로 찾은 창 개수: {len(matches)}")
for hwnd, pid, title in matches:
    print(f"  hwnd={hwnd}  pid={pid}  title={title!r}")

if len(matches) != 1:
    print("\n⚠️ 창이 1개가 아니다! 이게 원인일 가능성이 매우 높다.")
    print("   fault_injector랑 GamingAI Monitor가 서로 다른 창(pid)을")
    print("   잡고 있을 수 있다. 어느 pid가 진짜 게임 렌더 창인지 확인할 것.")

if matches:
    # 여러 개 잡혔더라도 일단 첫 번째로 테스트 (필요하면 인덱스 바꿔서 재실행)
    hwnd, pid, title = matches[0]
    proc = psutil.Process(pid)

    print(f"\n{pid}번 프로세스를 8초간 정지시키고 IsHungAppWindow를 관찰한다...")
    proc.suspend()
    try:
        for i in range(10):
            hung = win32gui.IsHungAppWindow(hwnd)
            print(f"  {i}초 경과 — IsHungAppWindow = {hung}")
            time.sleep(1)
    finally:
        proc.resume()
        print("프로세스 재개 완료. (혹시 몰라 강제로 다시 살려놨어)")