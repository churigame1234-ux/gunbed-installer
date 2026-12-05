"""Windows interface and command-line entry point for the combined installer."""

import argparse
import json
import os
import queue
import re
import sys
import threading
import traceback
from pathlib import Path

from engine import Installer


CANVAS = "#f2f4f6"
SURFACE = "#ffffff"
SOFT = "#f9fafb"
INK = "#191f28"
MUTED = "#4e5968"
LINE = "#dbe1e8"
BLUE = "#1765d2"
PRESSED = "#1154b5"
BLUE_SOFT = "#e8f3ff"
FONT = "맑은 고딕"


def resources():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "payload"


def main():
    filename = re.search(r"GunbedInstaller-([0-9.]+)(?:\s*\(\d+\))?\.exe$", Path(sys.executable).name, re.I)
    parser = argparse.ArgumentParser()
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--version", default=filename[1] if filename else "1.21.8")
    parser.add_argument("--minecraft-dir")
    parser.add_argument("--game-dir")
    parser.add_argument("--result-json")
    parser.add_argument("--smoke-gui", action="store_true")
    args = parser.parse_args()

    payload = resources()
    if (payload / "online.json").exists():
        from online import OnlineInstaller
        engine = OnlineInstaller(payload)
    else:
        engine = Installer(payload)
    root = Path(args.minecraft_dir or Path(os.environ.get("APPDATA", Path.home())) / ".minecraft")

    if args.install:
        try:
            engine.locations(root, args.version, args.game_dir)
            result = engine.install(root, args.version, args.game_dir)
        except Exception as error:
            result = {"success": False, "error": str(error)}
        if args.result_json:
            Path(args.result_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if sys.stdout:
            print(json.dumps(result, ensure_ascii=True))
        return 0 if result["success"] else 1

    return show_installer(engine, root, args)


def show_installer(engine, root, args):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    window = tk.Tk()
    release = getattr(engine, "release", {}).get("tag", "").removeprefix("v")
    window.title("Gunbed · 좀비 통합 설치기" + (f" {release}" if release else ""))
    window.geometry("740x698")
    window.minsize(680, 650)
    window.configure(background=CANVAS)
    window.option_add("*Font", (FONT, 10))
    window.option_add("*TCombobox*Listbox.background", SURFACE)
    window.option_add("*TCombobox*Listbox.foreground", INK)
    window.option_add("*TCombobox*Listbox.selectBackground", BLUE)
    window.option_add("*TCombobox*Listbox.selectForeground", SURFACE)

    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure("TFrame", background=CANVAS)
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("TLabel", background=CANVAS, foreground=INK)
    style.configure("Title.TLabel", foreground=INK, font=(FONT, 23, "bold"))
    style.configure("Subtitle.TLabel", foreground=MUTED)
    style.configure("Card.TLabel", background=SURFACE, foreground=INK)
    style.configure("Field.TLabel", background=SURFACE, foreground=INK, font=(FONT, 10, "bold"))
    style.configure("Sub.Card.TLabel", foreground=MUTED)
    style.configure("Error.Card.TLabel", foreground="#a52235", font=(FONT, 10, "bold"))
    style.configure("Success.Card.TLabel", foreground="#146448", font=(FONT, 10, "bold"))
    style.configure("TCombobox", padding=(10, 6), arrowcolor=MUTED)
    style.map("TCombobox", fieldbackground=[("readonly", SOFT)], foreground=[("readonly", INK)],
              bordercolor=[("focus", BLUE)], selectbackground=[("readonly", BLUE_SOFT)],
              selectforeground=[("readonly", INK)])
    style.configure("TEntry", padding=(10, 6), foreground=INK, fieldbackground=SOFT, bordercolor=LINE)
    style.map("TEntry", bordercolor=[("focus", BLUE)])
    style.configure("TButton", padding=(11, 7), background=SOFT, foreground=INK, bordercolor=LINE)
    style.map("TButton", background=[("active", BLUE_SOFT)], bordercolor=[("focus", BLUE)])
    style.configure("Horizontal.TProgressbar", background=BLUE, troughcolor=BLUE_SOFT,
                    bordercolor=BLUE_SOFT, lightcolor=BLUE, darkcolor=BLUE, thickness=7)

    def round_image(fill, outline=None):
        size, radius = 32, 12
        image = tk.PhotoImage(width=size, height=size)

        def inside(x, y, inset):
            low, high = radius, size - radius - 1
            dx = x - min(max(x, low), high)
            dy = y - min(max(y, low), high)
            return dx * dx + dy * dy <= (radius - inset) ** 2

        for y in range(size):
            for x in range(size):
                if inside(x, y, 0):
                    image.put(outline if outline and not inside(x, y, 2) else fill, (x, y))
        return image

    button_surfaces = (
        round_image(BLUE), round_image("#b5c4d8"), round_image("#0e4391"),
        round_image(BLUE, "#80b5ff"), round_image(PRESSED),
    )
    normal, disabled, pressed, focused, hover = button_surfaces
    style.element_create("Primary.border", "image", normal, ("disabled", disabled), ("pressed", pressed),
                         ("focus", focused), ("active", hover), border=13, sticky="nsew")
    style.layout("Primary.TButton", [
        ("Primary.border", {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})
        ]})
    ])
    style.configure("Primary.TButton", foreground=SURFACE, font=(FONT, 11, "bold"), padding=(12, 10))
    style.map("Primary.TButton", foreground=[("disabled", "#26384e")])

    frame = ttk.Frame(window, padding=(25, 19))
    frame.pack(fill="both", expand=True)
    heading = ttk.Frame(frame)
    heading.pack(fill="x", pady=(0, 14))
    ttk.Label(heading, text="Gunbed · 좀비 통합 설치기", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    if release:
        tk.Label(heading, text=release, background=BLUE_SOFT, foreground=PRESSED,
                 padx=9, pady=2, font=(FONT, 9, "bold")).grid(row=0, column=1, padx=(10, 0))
    ttk.Label(heading, text="게임 버전과 폴더를 선택하면 필수 모드를 함께 설치해요.",
              style="Subtitle.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))

    options = ttk.Frame(frame, style="Card.TFrame", padding=(17, 12))
    options.pack(fill="x")
    version = tk.StringVar(value=args.version)
    directory = tk.StringVar(value=str(root))
    mods_path = tk.StringVar()
    loader_path = tk.StringVar()

    ttk.Label(options, text="마인크래프트 버전", style="Field.TLabel").pack(anchor="w")
    combo = ttk.Combobox(options, textvariable=version, values=engine.versions, state="readonly")
    combo.pack(fill="x", pady=(4, 12))
    ttk.Label(options, text="설치할 게임 또는 mods 폴더", style="Field.TLabel").pack(anchor="w")

    def browse():
        selected = filedialog.askdirectory(parent=window, title="게임 또는 mods 폴더 선택",
                                           initialdir=directory.get())
        if selected:
            directory.set(selected)

    row = ttk.Frame(options, style="Card.TFrame")
    row.pack(fill="x", pady=(4, 9))
    choose = ttk.Button(row, text="폴더 선택", command=browse)
    choose.pack(side="right", padx=(8, 0))
    entry = ttk.Entry(row, textvariable=directory)
    entry.pack(side="left", fill="x", expand=True)

    paths = ttk.Frame(options, style="Card.TFrame")
    paths.pack(fill="x")
    paths.columnconfigure(1, weight=1)
    path_labels = []
    for index, (label, value) in enumerate((("모드", mods_path), ("Fabric Loader", loader_path))):
        ttk.Label(paths, text=label, style="Field.TLabel").grid(row=index, column=0, padx=(0, 10), sticky="nw")
        path_label = ttk.Label(paths, textvariable=value, style="Sub.Card.TLabel", wraplength=480)
        path_label.grid(row=index, column=1, sticky="ew")
        path_labels.append(path_label)
    def wrap_paths(event):
        for path_label in path_labels:
            path_label.configure(wraplength=max(160, event.width - 108))

    paths.bind("<Configure>", wrap_paths)
    ttk.Separator(options).pack(fill="x", pady=8)
    ttk.Label(options, text="필수 모드 7종(Sodium · Simple Blood 포함)만 백업 후 교체해요. 다른 모드·설정·월드는 유지해요.",
              style="Sub.Card.TLabel", wraplength=560).pack(anchor="w")

    activity = ttk.Frame(frame, style="Card.TFrame", padding=(17, 12))
    activity.pack(fill="both", expand=True, pady=(11, 0))
    status = tk.StringVar(value="설치할 준비가 됐어요.")
    status_label = ttk.Label(activity, textvariable=status, style="Field.TLabel", wraplength=560)
    status_label.pack(anchor="w")
    progress = ttk.Progressbar(activity, mode="indeterminate")
    progress.pack(fill="x", pady=(5, 7))
    log_panel = ttk.Frame(activity, style="Card.TFrame")
    log_panel.pack(fill="both", expand=True)
    scrollbar = ttk.Scrollbar(log_panel, orient="vertical")
    logs = tk.Text(log_panel, height=4, bg=SOFT, fg=MUTED, relief="flat", font=(FONT, 9),
                   padx=10, pady=6, state="disabled", wrap="word", yscrollcommand=scrollbar.set,
                   highlightthickness=1, highlightbackground=LINE, highlightcolor=BLUE)
    scrollbar.configure(command=logs.yview)
    scrollbar.pack(side="right", fill="y")
    logs.pack(side="left", fill="both", expand=True)

    messages = queue.Queue()
    busy = False
    footer = tk.StringVar()

    def refresh(*_):
        footer.set(f'설치 후 런처에서 “Gunbed + 좀비 {version.get()}”을 선택해 주세요.')
        try:
            loader_root, game = engine.locations(Path(directory.get()), version.get(), args.game_dir)
            mods_path.set(str(game / "mods"))
            loader_path.set(str(loader_root))
        except Exception:
            mods_path.set("설치 경로를 확인해 주세요.")
            loader_path.set("")

    def worker(root_path, selected_version):
        try:
            engine.locations(root_path, selected_version, args.game_dir)
            result = engine.install(root_path, selected_version, args.game_dir, lambda message: messages.put(("log", message)))
            messages.put(("success", result))
        except Exception as error:
            messages.put(("error", str(error)))

    def install():
        nonlocal busy
        if busy:
            return
        busy = True
        for widget in (button, combo, entry, choose):
            widget.configure(state="disabled")
        progress.start(12)
        status_label.configure(style="Field.TLabel")
        status.set("설치 중이에요.")
        threading.Thread(target=worker, args=(Path(directory.get()), version.get()), daemon=True).start()

    actions = ttk.Frame(frame)
    actions.pack(side="bottom", fill="x", pady=(11, 0))
    button = ttk.Button(actions, style="Primary.TButton", command=install)
    button.pack(fill="x")
    ttk.Label(actions, textvariable=footer, style="Subtitle.TLabel").pack(anchor="w", pady=(6, 0))

    def update_button(*_):
        button.configure(text=f"{version.get()} 설치하기")
        refresh()

    def append_log(message):
        logs.configure(state="normal")
        logs.insert("end", message + "\n")
        logs.see("end")
        logs.configure(state="disabled")

    def pump():
        nonlocal busy
        try:
            while True:
                kind, value = messages.get_nowait()
                if kind == "log":
                    append_log(value)
                    continue
                busy = False
                progress.stop()
                for widget in (button, entry, choose):
                    widget.configure(state="normal")
                combo.configure(state="readonly")
                if kind == "success":
                    status_label.configure(style="Success.Card.TLabel")
                    status.set("설치를 마쳤어요.")
                    profile = value["launcher_profile"]
                    details = f'Fabric Loader {value["loader"]}\n보존한 다른 모드 {len(value["preserved_other_mods"])}개'
                    messagebox.showinfo("설치 완료", f'{details}\n\n런처에서 “{profile}”을 선택해 주세요.', parent=window)
                else:
                    status_label.configure(style="Error.Card.TLabel")
                    status.set("설치를 마치지 못했어요. 아래에서 원인을 확인해 주세요.")
                    append_log(value)
                    messagebox.showerror("설치 확인", value, parent=window)
        except queue.Empty:
            pass
        window.after(100, pump)

    def close():
        if busy:
            messagebox.showinfo("설치 중", "설치가 끝날 때까지 잠시 기다려 주세요.", parent=window)
        else:
            window.destroy()

    exit_code = 0
    window.protocol("WM_DELETE_WINDOW", close)
    directory.trace_add("write", refresh)
    version.trace_add("write", update_button)
    update_button()
    window.after(100, pump)
    if args.smoke_gui:
        def smoke():
            nonlocal exit_code
            versions = list(combo["values"])
            selected = version.get()
            if versions:
                version.set(versions[-1])
            window.geometry("680x650")

            def check_layout():
                nonlocal exit_code
                window.update_idletasks()
                left, top = window.winfo_rootx(), window.winfo_rooty()
                right, bottom = left + window.winfo_width(), top + window.winfo_height()
                clipped = []

                def inspect(parent):
                    for child in parent.winfo_children():
                        if child.winfo_ismapped():
                            if child.winfo_rootx() < left or child.winfo_rooty() < top or (
                                child.winfo_rootx() + child.winfo_width() > right + 2
                                or child.winfo_rooty() + child.winfo_height() > bottom + 2
                            ):
                                clipped.append(str(child))
                        inspect(child)

                inspect(frame)
                version_updated = button["text"] == f"{version.get()} 설치하기" and version.get() in footer.get()
                result = {
                    "success": len(versions) == 9 and version_updated and not clipped and button.winfo_ismapped(),
                    "versions": versions,
                    "selected_version": selected,
                    "version_updated": version_updated,
                    "size": [window.winfo_width(), window.winfo_height()],
                    "clipped_widgets": clipped,
                }
                if args.result_json:
                    Path(args.result_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                exit_code = 0 if result["success"] else 1
                window.destroy()

            window.after(180, check_layout)

        window.after(500, smoke)
    window.mainloop()
    return exit_code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        path = Path(os.environ.get("TEMP", ".")) / "GunbedInstaller-error.log"
        path.write_text(traceback.format_exc(), encoding="utf-8")
        import tkinter.messagebox
        tkinter.messagebox.showerror("Gunbed 설치 오류", "설치기를 시작하지 못했어요.\n" + str(path))
        raise
