# 8-puzzle 
# Estado inicial: [[2,0,3], [4,8,5], [1,7,6]] (0 = espacio en blanco B)
# Estado final: [[1,2,3]], [8,0,4], [7,6,5]]

import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque 
import heapq
import time
import threading

GOAL_STATE = (1, 2, 3, 8, 4, 7, 6, 5) #Tupla
INITIAL_STATE = (2, 0, 3, 4, 8, 5, 1, 7, 6)

MOVES = {
    0: [1, 3],    1: [0, 2, 4],    2: [1, 5],
    3: [0, 4, 6], 4: [1, 3, 5, 7], 5: [2, 4, 8],
    6: [3, 7],    7: [4, 6, 8],    8: [5, 7]
}

MOVE_NAMES = {
    -3: "↑", 3: "↓", -1: "←", 1: "→"
}

def get_neighbors(state):
    # devuelve vecinos
    idx = state.index(0)
    neighbors = []
    for nb in MOVES[idx]:
        new_state = list(state)
        new_state[idx], new_state[nb] = new_state[nb], new_state[idx]
        diff = nb - idx
        neighbors.append((tuple(new_state), MOVE_NAMES.get(diff, "?")))
    return neighbors

def manhattan(state):
    # Heuristica distancia Manhattan
    goal_pos = {v: (i // 3, i % 3) for i, v in enumerate(GOAL_STATE)}
    dist = 0 
    for i, v in enumerate(state):
        if v != 0:
            gr, gc = goal_pos[v]
            cr, cc = i // 3, i % 3
            dist += abs(gr - cr) + abs(gc - cc)
    return dist

def bfs(start, goal):
    # BFS - devuelve 
    t0 = time.time()
    if start == goal:
        return [start], 0, 0.0
    queue = deque([(start, [start])])
    visited = {start}
    nodes = 0 
    while queue:
        state, path = queue.popleft()
        nodes += 1
        for nb, _ in get_neighbors(state):
            if nb == goal:
                elapsed = (time.time() - t0) * 1000
                return path + [nb], nodes, elapsed
            if nb not in visited:
                visited.add(nb)
                queue.append((nb, path + [nb]))
    return None, nodes, (time.time() - t0) *1000

def astar(start, goal):
    """A* con heurística Manhattan - devuelve (path, nodes_visited, time_ms)"""
    t0 = time.time()
    counter = 0
    heap = [(manhattan(start), 0, counter, start, [start])]
    visited = {}
    nodes = 0
    while heap:
        f, g, _, state, path = heapq.heappop(heap)
        if state == goal:
            elapsed = (time.time() - t0) * 1000
            return path, nodes, elapsed
        if state in visited and visited[state] <= g:
            continue
        visited[state] = g
        nodes += 1
        for nb, _ in get_neighbors(state):
            new_g = g + 1
            if nb not in visited or visited[nb] > new_g:
                counter += 1
                heapq.heappush(heap, (new_g + manhattan(nb), new_g, counter, nb, path + [nb]))
    return None, nodes, (time.time() - t0) * 1000



# INTERFAZ GRAFICA

COLORS = {
    "bg": "#1e1e2e",
    "panel": "#2a2a3e",
    "tile": "#6c5ce7",
    "tile_empty": "#2a2a3e",
    "tile_text": "#ffffff",
    "tile_goal": "#00b894",
    "accent": "#a29bfe",
    "bfs_color": "#e17055",
    "astar_color": "#00cec9",
    "text": "#dfe6e9",
    "step_bg": "#353550",
    "border": "#44445a",
    "btn": "#6c5ce7",
    "btn_hover": "#a29bfe",
    "btn_run_bfs": "#e17055",
    "btn_run_astar": "#00cec9",
}

TILE_SIZE = 80
GAP = 6
FONT_TILE = ("Segoe UI", 22, "bold")
FONT_LABEL = ("Segoe UI", 10)
FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_STAT = ("Segoe UI", 10)
FONT_BTN = ("Segoe UI", 10, "bold")


class PuzzleBoard(tk.Canvas):
    """Widget canvas que dibuja un tablero 3x3"""

    def __init__(self, parent, label_text, color, **kwargs):
        size = 3 * TILE_SIZE + 4 * GAP
        super().__init__(parent, width=size, height=size + 30,
                         bg=COLORS["panel"], highlightthickness=0, **kwargs)
        self.color = color
        self.label_text = label_text
        self._draw_state(INITIAL_STATE)

    def _draw_state(self, state):
        self.delete("all")
        size = 3 * TILE_SIZE + 4 * GAP
        # título del tablero
        self.create_text(size // 2, 12, text=self.label_text,
                         fill=self.color, font=FONT_LABEL)
        for i, val in enumerate(state):
            row, col = i // 3, i % 3
            x0 = GAP + col * (TILE_SIZE + GAP)
            y0 = 24 + GAP + row * (TILE_SIZE + GAP)
            x1, y1 = x0 + TILE_SIZE, y0 + TILE_SIZE
            if val == 0:
                self.create_rectangle(x0, y0, x1, y1,
                                      fill=COLORS["tile_empty"],
                                      outline=COLORS["border"], width=2)
            else:
                self.create_rectangle(x0, y0, x1, y1,
                                      fill=self.color,
                                      outline=COLORS["bg"], width=2)
                self.create_text((x0 + x1) // 2, (y0 + y1) // 2,
                                 text=str(val),
                                 fill=COLORS["tile_text"],
                                 font=FONT_TILE)

    def update_state(self, state):
        self._draw_state(state)


class AlgorithmPanel(tk.Frame):
    """Panel completo de un algoritmo (tablero + controles + stats)"""

    def __init__(self, parent, name, color, algo_func, **kwargs):
        super().__init__(parent, bg=COLORS["panel"],
                         highlightbackground=color,
                         highlightthickness=2, **kwargs)
        self.name = name
        self.color = color
        self.algo_func = algo_func
        self.path = []
        self.current_step = 0
        self.playing = False
        self.play_speed = 500  # ms entre pasos
        self._build_ui()

    def _build_ui(self):
        # Título
        tk.Label(self, text=self.name, font=FONT_TITLE,
                 fg=self.color, bg=COLORS["panel"]).pack(pady=(10, 4))

        # Tablero
        self.board = PuzzleBoard(self, f"Estado actual", self.color)
        self.board.pack(pady=4)

        # Estadísticas
        stats_frame = tk.Frame(self, bg=COLORS["panel"])
        stats_frame.pack(fill="x", padx=12, pady=4)

        self.lbl_nodes = self._stat_label(stats_frame, "Nodos explorados:", "0")
        self.lbl_steps = self._stat_label(stats_frame, "Pasos solución:", "—")
        self.lbl_time = self._stat_label(stats_frame, "Tiempo (ms):", "—")
        self.lbl_current = self._stat_label(stats_frame, "Paso actual:", "—")

        # Barra de progreso
        self.progress = ttk.Progressbar(self, orient="horizontal",
                                        length=270, mode="determinate")
        self.progress.pack(pady=4)

        # Botones de control
        ctrl = tk.Frame(self, bg=COLORS["panel"])
        ctrl.pack(pady=6)

        self.btn_run = tk.Button(ctrl, text=f"▶ Ejecutar {self.name}",
                                 font=FONT_BTN, bg=self.color, fg="white",
                                 relief="flat", padx=10, pady=5,
                                 command=self.run_algorithm)
        self.btn_run.grid(row=0, column=0, columnspan=3, pady=(0, 6))

        self.btn_prev = tk.Button(ctrl, text="◀ Anterior", font=FONT_BTN,
                                  bg=COLORS["step_bg"], fg=COLORS["text"],
                                  relief="flat", padx=8, pady=4,
                                  command=self.prev_step, state="disabled")
        self.btn_prev.grid(row=1, column=0, padx=4)

        self.btn_play = tk.Button(ctrl, text="⏵ Auto", font=FONT_BTN,
                                  bg=COLORS["step_bg"], fg=COLORS["text"],
                                  relief="flat", padx=8, pady=4,
                                  command=self.toggle_play, state="disabled")
        self.btn_play.grid(row=1, column=1, padx=4)

        self.btn_next = tk.Button(ctrl, text="Siguiente ▶", font=FONT_BTN,
                                  bg=COLORS["step_bg"], fg=COLORS["text"],
                                  relief="flat", padx=8, pady=4,
                                  command=self.next_step, state="disabled")
        self.btn_next.grid(row=1, column=2, padx=4)

        # Velocidad
        speed_frame = tk.Frame(self, bg=COLORS["panel"])
        speed_frame.pack(pady=(2, 8))
        tk.Label(speed_frame, text="Velocidad:", font=FONT_LABEL,
                 fg=COLORS["text"], bg=COLORS["panel"]).pack(side="left")
        self.speed_scale = tk.Scale(speed_frame, from_=100, to=1500,
                                    orient="horizontal", length=140,
                                    bg=COLORS["panel"], fg=COLORS["text"],
                                    highlightthickness=0, troughcolor=COLORS["bg"],
                                    command=self._on_speed_change)
        self.speed_scale.set(500)
        self.speed_scale.pack(side="left", padx=6)

    def _stat_label(self, parent, key, val):
        f = tk.Frame(parent, bg=COLORS["panel"])
        f.pack(fill="x", pady=1)
        tk.Label(f, text=key, font=FONT_STAT, fg=COLORS["accent"],
                 bg=COLORS["panel"], width=20, anchor="w").pack(side="left")
        lbl = tk.Label(f, text=val, font=FONT_STAT, fg=COLORS["text"],
                       bg=COLORS["panel"], anchor="w")
        lbl.pack(side="left")
        return lbl

    def _on_speed_change(self, val):
        self.play_speed = int(val)

    def run_algorithm(self):
        self.playing = False
        self.btn_play.config(text="⏵ Auto")
        self.btn_run.config(state="disabled", text="⏳ Calculando...")
        self.update()

        def _run():
            path, nodes, elapsed = self.algo_func(INITIAL_STATE, GOAL_STATE)
            self.after(0, lambda: self._on_result(path, nodes, elapsed))

        threading.Thread(target=_run, daemon=True).start()

    def _on_result(self, path, nodes, elapsed):
        self.btn_run.config(state="normal", text=f"▶ Ejecutar {self.name}")
        self.lbl_nodes.config(text=str(nodes))
        self.lbl_time.config(text=f"{elapsed:.2f}")
        if path is None:
            messagebox.showwarning("Sin solución", f"{self.name}: No se encontró solución.")
            return
        self.path = path
        self.current_step = 0
        self.lbl_steps.config(text=str(len(path) - 1))
        self.progress["maximum"] = len(path) - 1
        self._go_to_step(0)
        self.btn_prev.config(state="normal")
        self.btn_next.config(state="normal")
        self.btn_play.config(state="normal")

    def _go_to_step(self, step):
        self.current_step = step
        self.board.update_state(self.path[step])
        self.progress["value"] = step
        self.lbl_current.config(text=f"{step} / {len(self.path) - 1}")

    def next_step(self):
        if self.path and self.current_step < len(self.path) - 1:
            self._go_to_step(self.current_step + 1)

    def prev_step(self):
        if self.path and self.current_step > 0:
            self._go_to_step(self.current_step - 1)

    def toggle_play(self):
        self.playing = not self.playing
        if self.playing:
            self.btn_play.config(text="⏸ Pausar")
            self._auto_play()
        else:
            self.btn_play.config(text="⏵ Auto")

    def _auto_play(self):
        if not self.playing:
            return
        if self.current_step < len(self.path) - 1:
            self.next_step()
            self.after(self.play_speed, self._auto_play)
        else:
            self.playing = False
            self.btn_play.config(text="⏵ Auto")

    def reset(self):
        self.playing = False
        self.path = []
        self.current_step = 0
        self.btn_play.config(text="⏵ Auto", state="disabled")
        self.btn_prev.config(state="disabled")
        self.btn_next.config(state="disabled")
        self.board.update_state(INITIAL_STATE)
        self.lbl_nodes.config(text="0")
        self.lbl_steps.config(text="—")
        self.lbl_time.config(text="—")
        self.lbl_current.config(text="—")
        self.progress["value"] = 0


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("8-Puzzle Solver — BFS vs A*")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self._build_ui()

    def _build_ui(self):
        # ── Header ──
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", padx=20, pady=(18, 6))
        tk.Label(header, text="🧩  8-Puzzle Solver",
                 font=("Segoe UI", 18, "bold"),
                 fg=COLORS["accent"], bg=COLORS["bg"]).pack(side="left")
        tk.Label(header, text="BFS  vs  A*",
                 font=("Segoe UI", 13),
                 fg=COLORS["text"], bg=COLORS["bg"]).pack(side="right")

        # ── Estado inicial y final (referencia) ──
        ref_frame = tk.Frame(self, bg=COLORS["bg"])
        ref_frame.pack(pady=6)

        self._draw_ref_board(ref_frame, "Estado Inicial", INITIAL_STATE,
                             COLORS["bfs_color"])
        tk.Label(ref_frame, text=" ⟶ ", font=("Segoe UI", 24),
                 fg=COLORS["text"], bg=COLORS["bg"]).pack(side="left", padx=10)
        self._draw_ref_board(ref_frame, "Estado Final", GOAL_STATE,
                             COLORS["astar_color"])

        # ── Paneles de algoritmos ──
        panels = tk.Frame(self, bg=COLORS["bg"])
        panels.pack(padx=20, pady=10)

        self.bfs_panel = AlgorithmPanel(panels, "BFS",
                                        COLORS["bfs_color"], bfs)
        self.bfs_panel.pack(side="left", padx=10)

        # Separador
        sep = tk.Frame(panels, width=2, bg=COLORS["border"])
        sep.pack(side="left", fill="y", padx=4)

        self.astar_panel = AlgorithmPanel(panels, "A*",
                                          COLORS["astar_color"], astar)
        self.astar_panel.pack(side="left", padx=10)

        # ── Botón ejecutar ambos + reset ──
        bottom = tk.Frame(self, bg=COLORS["bg"])
        bottom.pack(pady=(4, 16))

        tk.Button(bottom, text="▶▶ Ejecutar AMBOS",
                  font=FONT_BTN, bg=COLORS["btn"], fg="white",
                  relief="flat", padx=14, pady=7,
                  command=self.run_both).pack(side="left", padx=8)

        tk.Button(bottom, text="⟳ Reset",
                  font=FONT_BTN, bg=COLORS["step_bg"], fg=COLORS["text"],
                  relief="flat", padx=14, pady=7,
                  command=self.reset_all).pack(side="left", padx=8)

    def _draw_ref_board(self, parent, title, state, color):
        """Dibuja un tablero de referencia pequeño"""
        SMALL = 44
        G = 4
        size = 3 * SMALL + 4 * G
        frame = tk.Frame(parent, bg=COLORS["bg"])
        frame.pack(side="left")
        tk.Label(frame, text=title, font=("Segoe UI", 9, "bold"),
                 fg=color, bg=COLORS["bg"]).pack()
        c = tk.Canvas(frame, width=size, height=size,
                      bg=COLORS["panel"], highlightthickness=0)
        c.pack()
        for i, val in enumerate(state):
            row, col = i // 3, i % 3
            x0 = G + col * (SMALL + G)
            y0 = G + row * (SMALL + G)
            x1, y1 = x0 + SMALL, y0 + SMALL
            fill = COLORS["tile_empty"] if val == 0 else color
            c.create_rectangle(x0, y0, x1, y1,
                                fill=fill, outline=COLORS["bg"], width=2)
            if val != 0:
                c.create_text((x0 + x1) // 2, (y0 + y1) // 2,
                              text=str(val),
                              fill="white",
                              font=("Segoe UI", 14, "bold"))

    def run_both(self):
        self.bfs_panel.run_algorithm()
        self.after(200, self.astar_panel.run_algorithm)

    def reset_all(self):
        self.bfs_panel.reset()
        self.astar_panel.reset()


if __name__ == "__main__":
    app = App()
    app.mainloop()