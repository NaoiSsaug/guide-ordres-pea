"""
Animations Manim Community — Simulateur PEA Crédit Agricole (simulateur.html)
7 scènes recalées exactement sur les cours, S1/R1 et noms de fichiers attendus :
  Video01EtfLimite            -> videos/01_etf_limite.mp4
  Video02StlapPurge           -> videos/02_stlap_purge.mp4
  Video03TteStopFixe          -> videos/03_tte_stop_fixe.mp4
  Video04TteSuiveurDividende  -> videos/04_tte_suiveur_dividende.mp4
  Video05TteTactique          -> videos/05_tte_tactique.mp4
  Video06StmpaCassurePlage    -> videos/06_stmpa_cassure_plage.mp4
  Video07UbiPlageVente        -> videos/07_ubi_plage_vente.mp4

Sans LaTeX requis (Text uniquement) — fonctionne via GitHub Actions ou localement.
Cours, carnets d'ordres et dividendes fictifs à but pédagogique.
"""

import glob
import os
import subprocess
import sys

import numpy as np
from manim import *

# ── Palette harmonisée avec index.html / guide PDF ───────────────────────────
BG = "#F4F8F9"
PETROL = "#07303B"
INK = "#0B2A33"
SOFT = "#4C646C"
GRID = "#D3DFE2"
BUY = "#00799E"
SELL = "#CC3D0C"
GOLD = "#FFC633"
GREY_LINE = "#93A6AC"

config.background_color = BG


def make_label(txt, size=20, color=INK, bold=False):
    return Text(
        txt,
        font="sans-serif",
        font_size=size,
        color=color,
        weight=BOLD if bold else NORMAL,
    )


def make_badge(txt, bg_color, fg_color=WHITE, font_size=16, pad_x=0.16, pad_y=0.08):
    t = make_label(txt, size=font_size, color=fg_color, bold=True)
    r = RoundedRectangle(
        corner_radius=0.10,
        width=t.width + 2 * pad_x,
        height=t.height + 2 * pad_y,
    )
    r.set_fill(bg_color, opacity=1).set_stroke(width=0)
    t.move_to(r.get_center())
    return VGroup(r, t)


def make_header(title, subtitle, accent=PETROL, text_color=WHITE, sub_color="#DCE8EC"):
    bar = (
        Rectangle(width=config.frame_width + 0.1, height=1.18)
        .set_fill(accent, opacity=1)
        .set_stroke(width=0)
    )
    bar.to_edge(UP, buff=0)
    t = make_label(title, size=31, color=text_color, bold=True)
    st = make_label(subtitle, size=17, color=sub_color, bold=False)
    grp = VGroup(t, st).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
    grp.move_to(bar.get_left() + RIGHT * (grp.width / 2 + 0.50))
    return VGroup(bar, grp)


def make_axes(x_max, y_min, y_max, y_step, x_len=8.2, y_len=4.05, shift_vec=LEFT * 0.68 + DOWN * 0.34):
    ax = Axes(
        x_range=[0, x_max, 1],
        y_range=[y_min, y_max, y_step],
        x_length=x_len,
        y_length=y_len,
        tips=False,
        axis_config={"color": "#7D949B", "stroke_width": 2},
        y_axis_config={"include_numbers": False, "include_ticks": True},
        x_axis_config={"include_ticks": False},
    )
    ax.move_to(ORIGIN + shift_vec)
    grid = VGroup()
    n_steps = int(round((y_max - y_min) / y_step))
    for i in range(n_steps + 1):
        y_val = round(y_min + i * y_step, 4)
        line = Line(ax.c2p(0, y_val), ax.c2p(x_max, y_val), stroke_color=GRID, stroke_width=1.2)
        lbl = make_label(f"{y_val:.2f}".replace(".", ",") + " €", size=15, color=SOFT)
        lbl.next_to(ax.c2p(0, y_val), LEFT, buff=0.14)
        grid.add(line, lbl)
    return ax, grid


def polyline_from_pts(ax, pts, color=INK, stroke_width=4.2):
    mob = VMobject(stroke_color=color, stroke_width=stroke_width)
    mob.set_points_as_corners([ax.c2p(x, y) for x, y in pts])
    return mob


def dashed_polyline_from_pts(ax, pts, color=SELL, stroke_width=3.6, dash_len=0.14, gap_len=0.10):
    """Construit des tirets réguliers le long d'une polyligne (robuste sur toutes versions de Manim)."""
    screen_pts = [np.array(ax.c2p(x, y), dtype=float) for x, y in pts]
    group = VGroup()
    if len(screen_pts) < 2:
        return group

    drawing = True
    remaining = dash_len
    for i in range(len(screen_pts) - 1):
        p0 = screen_pts[i]
        p1 = screen_pts[i + 1]
        vec = p1 - p0
        seg_len = float(np.linalg.norm(vec))
        if seg_len < 1e-5:
            continue
        direction = vec / seg_len
        pos = 0.0
        while pos < seg_len - 1e-5:
            step = min(remaining, seg_len - pos)
            if drawing:
                a = p0 + direction * pos
                b = p0 + direction * (pos + step)
                group.add(Line(a, b, stroke_color=color, stroke_width=stroke_width))
            pos += step
            remaining -= step
            if remaining <= 1e-5:
                drawing = not drawing
                remaining = dash_len if drawing else gap_len
    return group


def interp_pts(pts, x_val):
    if x_val <= pts[0][0]:
        return pts[0][1]
    if x_val >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= x_val <= x1:
            t = (x_val - x0) / max(1e-9, (x1 - x0))
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def sub_pts(pts, x_end):
    out = []
    for x, y in pts:
        if x <= x_end:
            out.append((x, y))
        else:
            break
    if not out:
        return [pts[0], (x_end, interp_pts(pts, x_end))]
    if out[-1][0] < x_end:
        out.append((x_end, interp_pts(pts, x_end)))
    if len(out) < 2:
        out.append((out[0][0] + 1e-3, out[0][1]))
    return out


# ── 1. ETF S&P 500 (ESE) : Cours limité sur S1 vs piège stop -4 % ────────────
class Video01EtfLimite(Scene):
    def construct(self):
        self.add(
            make_header(
                "ETF : toujours Cours limité",
                "S&P 500 (ESE) · Cours 28,00 € · S1 : 27,20 € · R1 : 29,00 €",
                GOLD,
                text_color=INK,
                sub_color=PETROL,
            )
        )
        ax, grid = make_axes(10, 26.5, 29.5, 0.5)
        self.add(grid, ax)

        # Séquence A : Achat Cours limité sur S1 (27,20 €)
        lim_line = Line(ax.c2p(0, 27.20), ax.c2p(10, 27.20), color=BUY, stroke_width=3.4)
        lim_tag = make_badge("Limite S1 : 27,20 €", BUY, WHITE, 15).next_to(ax.c2p(10, 27.20), RIGHT, buff=0.14)
        status = make_badge("Achat Cours limité : attend le repli sur S1", BUY, WHITE, 17).to_edge(DOWN, buff=0.30)

        pts_a1 = [(0, 28.00), (1.4, 28.25), (2.7, 27.65), (4.0, 27.85), (5.2, 27.20)]
        pts_a2 = [(5.2, 27.20), (6.8, 27.95), (8.3, 28.40), (10.0, 28.90)]
        ca1 = polyline_from_pts(ax, pts_a1, color=INK)
        ca2 = polyline_from_pts(ax, pts_a2, color=BUY)
        dot_a = Dot(ax.c2p(5.2, 27.20), radius=0.13, color=BUY).set_stroke(WHITE, 3)

        self.play(Create(lim_line), FadeIn(lim_tag), FadeIn(status), run_time=0.7)
        self.play(Create(ca1), run_time=1.9, rate_func=linear)
        self.play(FadeIn(dot_a, scale=1.5), run_time=0.45)
        self.play(Create(ca2), run_time=1.4, rate_func=linear)
        self.wait(0.8)

        # Séquence B : Pourquoi un stop -4 % (26,88 €) piège sur un ETF
        stop_line = DashedLine(ax.c2p(0, 26.88), ax.c2p(10, 26.88), color=SELL, dash_length=0.14, stroke_width=3.4)
        stop_tag = make_badge("Stop −4 % : 26,88 €", SELL, WHITE, 15).next_to(ax.c2p(10, 26.88), RIGHT, buff=0.14)
        status_b = make_badge("Piège ETF : un stop −4 % vend au creux avant le rebond !", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)

        pts_b1 = [(0, 28.00), (1.3, 28.30), (2.6, 27.55), (4.0, 26.88)]
        pts_b2 = [(4.0, 26.88), (5.6, 27.80), (7.1, 27.60), (8.6, 28.55), (10.0, 29.00)]
        cb1 = polyline_from_pts(ax, pts_b1, color=INK)
        cb2 = polyline_from_pts(ax, pts_b2, color=BUY)
        dot_b = Dot(ax.c2p(4.0, 26.88), radius=0.13, color=SELL).set_stroke(WHITE, 3)

        self.play(
            FadeOut(lim_line), FadeOut(lim_tag), FadeOut(ca1), FadeOut(ca2), FadeOut(dot_a),
            Create(stop_line), FadeIn(stop_tag), Transform(status, status_b),
            run_time=0.7,
        )
        self.play(Create(cb1), run_time=1.7, rate_func=linear)
        self.play(FadeIn(dot_b, scale=1.5), run_time=0.45)
        status_c = make_badge("L'ETF repart à 29,00 €… sans vous (+frais doublés)", PETROL, WHITE, 17).to_edge(DOWN, buff=0.30)
        self.play(Create(cb2), Transform(status, status_c), run_time=1.8, rate_func=linear)
        self.wait(1.8)


# ── 2. Stellantis (STLAP) : Vente Cours limité d'allègement sur R1 ───────────
class Video02StlapPurge(Scene):
    def construct(self):
        self.add(
            make_header(
                "Vendre — Cours limité (purge)",
                "Stellantis (STLAP) · Cours 3,00 € (PRU 4,50 €) · R1 : 3,40 €",
                SELL,
            )
        )
        ax, grid = make_axes(10, 2.6, 3.6, 0.2)
        self.add(grid, ax)

        r1_line = Line(ax.c2p(0, 3.40), ax.c2p(10, 3.40), color=SELL, stroke_width=3.5)
        r1_tag = make_badge("Limite R1 : 3,40 €", SELL, WHITE, 15).next_to(ax.c2p(10, 3.40), RIGHT, buff=0.14)
        start_tag = make_badge("3,00 €", GOLD, INK, 15).next_to(ax.c2p(0.1, 3.00), UP, buff=0.12).shift(RIGHT * 0.45)
        status = make_badge("Allègement en attente sur R1 (pas de stop sur une perte)", PETROL, WHITE, 17).to_edge(DOWN, buff=0.30)

        self.play(Create(r1_line), FadeIn(r1_tag), FadeIn(start_tag), FadeIn(status), run_time=0.8)

        pts_up = [(0, 3.00), (1.7, 2.86), (3.3, 3.12), (4.6, 3.05), (6.0, 3.40)]
        pts_after = [(6.0, 3.40), (7.6, 3.22), (10.0, 2.94)]

        c1 = polyline_from_pts(ax, pts_up, color=INK)
        self.play(Create(c1), run_time=2.3, rate_func=linear)

        dot = Dot(ax.c2p(6.0, 3.40), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        ok_badge = make_badge("200 titres allégés à 3,40 € ou mieux", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)
        self.play(FadeIn(dot, scale=1.5), Transform(status, ok_badge), run_time=0.55)

        c2 = polyline_from_pts(ax, pts_after, color=GREY_LINE, stroke_width=3.4)
        self.play(Create(c2), run_time=1.4, rate_func=linear)

        trap_note = make_badge(
            "Piège : limiter à 2,80 € sous 3,00 € vend aussitôt au marché !",
            GOLD,
            INK,
            16,
        ).next_to(ax.c2p(5.0, 2.72), UP, buff=0.06)
        self.play(FadeIn(trap_note), run_time=0.65)
        self.wait(1.8)


# ── 3. TotalEnergies (TTE) : Stop fixe (Seuil de déclenchement) ──────────────
class Video03TteStopFixe(Scene):
    def construct(self):
        self.add(
            make_header(
                "Vendre — Seuil de déclenchement (stop fixe)",
                "TotalEnergies (TTE) · Cours 80,00 € (PRU 74,00 €) · Stop : 79,00 €",
                SELL,
            )
        )
        ax, grid = make_axes(10, 77.5, 81.5, 1.0)
        self.add(grid, ax)

        stop_line = DashedLine(ax.c2p(0, 79.00), ax.c2p(10, 79.00), color=SELL, dash_length=0.15, stroke_width=3.5)
        stop_tag = make_badge("Seuil 79,00 €", SELL, WHITE, 16).next_to(ax.c2p(10, 79.00), RIGHT, buff=0.14)
        start_tag = make_badge("80,00 €", GOLD, INK, 15).next_to(ax.c2p(0.1, 80.00), UP, buff=0.12).shift(RIGHT * 0.45)
        status = make_badge("Option suiveur décochée : le seuil reste fixe à 79,00 €", PETROL, WHITE, 17).to_edge(DOWN, buff=0.30)

        self.play(Create(stop_line), FadeIn(stop_tag), FadeIn(start_tag), FadeIn(status), run_time=0.8)

        pts_pre = [(0, 80.00), (1.6, 80.75), (3.0, 80.25), (4.4, 79.55), (5.5, 79.00)]
        pts_after = [(5.5, 79.00), (7.0, 78.40), (8.6, 78.10), (10.0, 77.85)]

        c1 = polyline_from_pts(ax, pts_pre, color=INK)
        self.play(Create(c1), run_time=2.4, rate_func=linear)

        dot = Dot(ax.c2p(5.5, 79.00), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        hit_badge = make_badge("79,00 € touché → vente au marché (titre liquide CAC 40)", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)
        self.play(FadeIn(dot, scale=1.5), Transform(status, hit_badge), run_time=0.55)

        c2 = polyline_from_pts(ax, pts_after, color=GREY_LINE, stroke_width=3.4)
        self.play(Create(c2), run_time=1.5, rate_func=linear)
        self.wait(1.8)


# ── 4. TotalEnergies (TTE) : Stop suiveur + piège du dividende ───────────────
class Video04TteSuiveurDividende(Scene):
    def construct(self):
        self.add(
            make_header(
                "Stop suiveur & piège du dividende",
                "TotalEnergies (TTE) · Écart 1,60 € (2 %) · Coupon 0,90 € le 31/12/2026",
                SELL,
            )
        )
        ax, grid = make_axes(10, 77.5, 83.5, 1.0)
        self.add(grid, ax)

        # Séquence 1 : le stop suiveur accompagne la hausse et verrouille +1,40 €
        gap = 1.60
        pts = [
            (0.0, 80.00), (1.0, 80.80), (1.8, 80.20), (3.0, 81.90),
            (3.9, 81.10), (5.2, 83.00), (6.4, 82.20), (7.4, 81.40),
        ]
        pts_after = [(7.4, 81.40), (8.6, 80.10), (10.0, 79.30)]

        tracker = ValueTracker(0.25)

        def build_curve():
            return polyline_from_pts(ax, sub_pts(pts, tracker.get_value()), color=INK, stroke_width=4.3)

        def build_stop():
            sp = sub_pts(pts, tracker.get_value())
            hi = 80.00
            st = []
            for x, y in sp:
                hi = max(hi, y)
                st.append((x, hi - gap))
            return dashed_polyline_from_pts(ax, st, color=SELL, stroke_width=3.6)

        def build_readout():
            sp = sub_pts(pts, tracker.get_value())
            hi = max(80.00, max(y for _, y in sp))
            s_val = hi - gap
            return make_badge(
                f"Plus haut : {hi:.2f} €   |   Seuil relevé : {s_val:.2f} €".replace(".", ","),
                PETROL,
                WHITE,
                17,
            ).to_edge(DOWN, buff=0.30)

        curve_dyn = always_redraw(build_curve)
        stop_dyn = always_redraw(build_stop)
        readout = always_redraw(build_readout)
        init_tag = make_badge("Départ 78,40 €", SELL, WHITE, 14).next_to(ax.c2p(0.1, 78.40), DOWN, buff=0.12).shift(RIGHT * 0.9)

        self.add(curve_dyn, stop_dyn, readout, init_tag)
        self.play(tracker.animate.set_value(7.4), run_time=3.8, rate_func=linear)
        curve_dyn.clear_updaters()
        stop_dyn.clear_updaters()
        readout.clear_updaters()

        dot_sell = Dot(ax.c2p(7.4, 81.40), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        peak_dot = Dot(ax.c2p(5.2, 83.00), radius=0.09, color=INK)
        peak_lbl = make_badge("Pic 83,00 €", GOLD, INK, 14).next_to(peak_dot, UP, buff=0.10)
        sell_tag = make_badge("Vendu 81,40 €", SELL, WHITE, 15).next_to(ax.c2p(10, 81.40), RIGHT, buff=0.14)
        after_line = polyline_from_pts(ax, pts_after, color=GREY_LINE, stroke_width=3.2)
        sell_badge = make_badge("Stop suiveur déclenché : +1,40 € / action verrouillés", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)

        self.play(
            FadeIn(peak_dot), FadeIn(peak_lbl), FadeIn(dot_sell, scale=1.5),
            FadeIn(sell_tag), Transform(readout, sell_badge),
            run_time=0.65,
        )
        self.play(Create(after_line), run_time=1.0, rate_func=linear)
        self.wait(0.8)

        # Séquence 2 : Piège du détachement le 31/12 à 09h00 (pic 80,95 € → seuil verrouillé 79,35 €)
        seq1_mobs = VGroup(curve_dyn, stop_dyn, init_tag, dot_sell, peak_dot, peak_lbl, sell_tag, after_line)
        div_line = DashedLine(ax.c2p(5.0, 77.5), ax.c2p(5.0, 83.5), color=PETROL, dash_length=0.14, stroke_width=2.6)
        div_lbl = make_badge("31/12 à 09h00 (détachement)", PETROL, WHITE, 14).next_to(ax.c2p(5.0, 83.5), UP, buff=0.06)
        st_lock = DashedLine(ax.c2p(0, 79.35), ax.c2p(10, 79.35), color=SELL, dash_length=0.14, stroke_width=3.4)
        st_lock_tag = make_badge("Seuil 79,35 €", SELL, WHITE, 15).next_to(ax.c2p(10, 79.35), RIGHT, buff=0.14)
        pts_d1 = [(0, 80.00), (1.8, 80.95), (3.4, 80.30), (4.85, 80.00)]
        cd1 = polyline_from_pts(ax, pts_d1, color=INK)
        div_status = make_badge("Si laissé actif au 31/12 (pic 80,95 € → seuil 79,35 €)…", PETROL, WHITE, 16).to_edge(DOWN, buff=0.30)

        self.play(
            FadeOut(seq1_mobs),
            FadeIn(div_line), FadeIn(div_lbl), Create(st_lock), FadeIn(st_lock_tag),
            Transform(readout, div_status),
            run_time=0.7,
        )
        self.play(Create(cd1), run_time=1.5, rate_func=linear)

        drop_arr = Arrow(ax.c2p(5.1, 80.00), ax.c2p(5.1, 79.10), buff=0.02, color=SELL, stroke_width=4.5)
        drop_lbl = make_badge("−0,90 € coupon", SELL, WHITE, 14).next_to(drop_arr, LEFT, buff=0.14)
        hit_d = Dot(ax.c2p(5.1, 79.10), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        cd2 = polyline_from_pts(ax, [(5.1, 79.10), (7.5, 79.60), (10.0, 79.85)], color=GREY_LINE, stroke_width=3.2)
        end_msg = make_badge("Stop sauté à 9h00 ! Réglez la date JJ/MM/AAAA ≤ 30/12/2026.", GOLD, INK, 16).to_edge(DOWN, buff=0.30)

        self.play(GrowArrow(drop_arr), FadeIn(drop_lbl), FadeIn(hit_d, scale=1.5), Transform(readout, end_msg), run_time=0.8)
        self.play(Create(cd2), run_time=1.1, rate_func=linear)
        self.wait(1.9)


# ── 5. TotalEnergies (TTE) : Ordre tactique OCO et règle ±1 % ────────────────
class Video05TteTactique(Scene):
    def construct(self):
        self.add(
            make_header(
                "Achat — Ordre tactique (OCO)",
                "TotalEnergies (TTE) · Achat 80,00 € · R1 : 82,50 € · S1 : 78,00 €",
                PETROL,
            )
        )
        ax, grid = make_axes(10, 77.0, 84.0, 1.0)
        self.add(grid, ax)

        # Zone interdite ±1 % : [79,20 € ; 80,80 €]
        w_ax = ax.c2p(10, 0)[0] - ax.c2p(0, 0)[0]
        h_forb = ax.c2p(0, 80.80)[1] - ax.c2p(0, 79.20)[1]
        forb = Rectangle(width=w_ax, height=h_forb).set_fill("#C9D6DA", opacity=0.65).set_stroke(width=0)
        forb.move_to(ax.c2p(5.0, 80.0))
        forb_lbl = make_label("Zone refusée : < 1 % (79,20 € – 80,80 €)", size=16, color=INK, bold=True)
        forb_lbl.move_to(ax.c2p(5.5, 80.0))

        tp_line = Line(ax.c2p(0, 82.50), ax.c2p(10, 82.50), color=BUY, stroke_width=3.5)
        sl_line = DashedLine(ax.c2p(0, 78.00), ax.c2p(10, 78.00), color=SELL, dash_length=0.15, stroke_width=3.5)
        tp_tag = make_badge("Gain R1 : 82,50 €", BUY, WHITE, 15).next_to(ax.c2p(10, 82.50), RIGHT, buff=0.14)
        sl_tag = make_badge("Perte S1 : 78,00 €", SELL, WHITE, 15).next_to(ax.c2p(10, 78.00), RIGHT, buff=0.14)
        buy_dot = Dot(ax.c2p(0.6, 80.00), radius=0.12, color=BUY).set_stroke(WHITE, 2.5)
        buy_tag = make_badge("Achat 80,00 €", BUY, WHITE, 14).next_to(buy_dot, UP, buff=0.12).shift(RIGHT * 0.45)

        status = make_badge("Dès l'achat exécuté, 2 ventes liées (OCO, 1 an) sont posées", PETROL, WHITE, 16).to_edge(DOWN, buff=0.30)
        self.play(
            FadeIn(forb), FadeIn(forb_lbl), Create(tp_line), Create(sl_line),
            FadeIn(tp_tag), FadeIn(sl_tag), FadeIn(buy_dot), FadeIn(buy_tag), FadeIn(status),
            run_time=0.9,
        )

        pts_tp = [(0.6, 80.00), (2.1, 80.65), (3.3, 80.25), (4.9, 81.55), (6.4, 82.50)]
        c_tp = polyline_from_pts(ax, pts_tp, color=INK)
        self.play(Create(c_tp), run_time=2.3, rate_func=linear)

        tp_hit = Dot(ax.c2p(6.4, 82.50), radius=0.14, color=BUY).set_stroke(WHITE, 3)
        cancel_lbl = make_badge("ANNULÉ AUTOMATIQUEMENT", SELL, WHITE, 15).move_to(ax.c2p(5.2, 78.00))
        ok_status = make_badge("Gain encaissé à 82,50 € → la branche perte disparaît", BUY, WHITE, 17).to_edge(DOWN, buff=0.30)

        self.play(
            FadeIn(tp_hit, scale=1.5),
            sl_line.animate.set_stroke(opacity=0.22),
            sl_tag.animate.set_opacity(0.25),
            FadeIn(cancel_lbl),
            Transform(status, ok_status),
            run_time=0.9,
        )
        self.wait(1.9)


# ── 6. STMicroelectronics (STMPA) : Achat Plage de déclenchement (R1) ────────
class Video06StmpaCassurePlage(Scene):
    def construct(self):
        self.add(
            make_header(
                "Achat — Plage de déclenchement",
                "STMicroelectronics (STMPA) · Seuil R1 : 45,00 € · Limite : 45,60 €",
                BUY,
            )
        )
        ax, grid = make_axes(10, 41.0, 47.0, 1.0)
        self.add(grid, ax)

        zone = Rectangle(
            width=ax.c2p(10, 0)[0] - ax.c2p(0, 0)[0],
            height=ax.c2p(0, 45.60)[1] - ax.c2p(0, 45.00)[1],
        ).set_fill(BUY, opacity=0.16).set_stroke(width=0)
        zone.move_to(ax.c2p(5, 45.30))

        seuil_line = DashedLine(ax.c2p(0, 45.00), ax.c2p(10, 45.00), color=BUY, dash_length=0.15, stroke_width=3.2)
        lim_line = Line(ax.c2p(0, 45.60), ax.c2p(10, 45.60), color=PETROL, stroke_width=3.0)
        t_s = make_badge("2e : Seuil 45,00 €", BUY, WHITE, 14).next_to(ax.c2p(10, 45.00), RIGHT, buff=0.14).shift(DOWN * 0.14)
        t_l = make_badge("1er : Limite 45,60 €", PETROL, WHITE, 14).next_to(ax.c2p(10, 45.60), RIGHT, buff=0.14).shift(UP * 0.14)
        self.add(zone, seuil_line, lim_line, t_s, t_l)

        status = make_badge("Scénario A : cassure douce → achat à 45,30 € (plafond respecté)", BUY, WHITE, 16).to_edge(DOWN, buff=0.30)
        self.play(FadeIn(status), run_time=0.5)

        pts_a = [(0, 42.00), (1.8, 43.25), (3.1, 42.75), (4.8, 45.00), (5.6, 45.30)]
        ca = polyline_from_pts(ax, pts_a, color=INK)
        dot_a = Dot(ax.c2p(5.6, 45.30), radius=0.13, color=BUY).set_stroke(WHITE, 3)
        self.play(Create(ca), run_time=2.2, rate_func=linear)
        self.play(FadeIn(dot_a, scale=1.5), run_time=0.45)
        self.wait(0.8)

        # Scénario B : gap haussier au-dessus du plafond
        status_b = make_badge("Scénario B : gap à 46,00 € (> 45,60 €) → NON exécuté", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)
        cb1 = polyline_from_pts(ax, [(0, 42.00), (2.4, 43.75), (4.0, 44.30)], color=SELL)
        cb2 = polyline_from_pts(ax, [(4.2, 46.00), (6.8, 46.40), (9.6, 46.15)], color=SELL)
        gap_dot = Dot(ax.c2p(4.2, 46.00), radius=0.12, color=SELL).set_stroke(WHITE, 2.5)
        gap_lbl = make_badge("Gap 46,00 € > 45,60 €", SELL, WHITE, 15).next_to(gap_dot, UP, buff=0.10).shift(RIGHT * 0.45)

        self.play(FadeOut(ca), FadeOut(dot_a), Transform(status, status_b), run_time=0.6)
        self.play(Create(cb1), run_time=1.0, rate_func=linear)
        self.play(FadeIn(gap_dot), FadeIn(gap_lbl), Create(cb2), run_time=1.6, rate_func=linear)
        self.wait(1.9)


# ── 7. Ubisoft (UBI) : Vente Plage de déclenchement (plancher & gap) ─────────
class Video07UbiPlageVente(Scene):
    def construct(self):
        self.add(
            make_header(
                "Vendre — Plage de déclenchement (carnet creux)",
                "Ubisoft (UBI) · Seuil S1 : 11,20 € · Limite plancher : 10,80 €",
                SELL,
            )
        )
        ax, grid = make_axes(10, 10.0, 12.5, 0.5)
        self.add(grid, ax)

        w_ax = ax.c2p(10, 0)[0] - ax.c2p(0, 0)[0]
        h_band = ax.c2p(0, 11.20)[1] - ax.c2p(0, 10.80)[1]
        band = Rectangle(width=w_ax, height=h_band).set_fill(SELL, opacity=0.15).set_stroke(width=0)
        band.move_to(ax.c2p(5.0, 11.00))

        seuil_line = DashedLine(ax.c2p(0, 11.20), ax.c2p(10, 11.20), color=SELL, dash_length=0.15, stroke_width=3.2)
        lim_line = Line(ax.c2p(0, 10.80), ax.c2p(10, 10.80), color=PETROL, stroke_width=3.2)
        t_s = make_badge("2e : Seuil 11,20 €", SELL, WHITE, 14).next_to(ax.c2p(10, 11.20), RIGHT, buff=0.14).shift(UP * 0.14)
        t_l = make_badge("1er : Limite 10,80 €", PETROL, WHITE, 14).next_to(ax.c2p(10, 10.80), RIGHT, buff=0.14).shift(DOWN * 0.14)
        self.add(band, seuil_line, lim_line, t_s, t_l)

        # Scénario A : baisse régulière -> vendu dans la plage (11,00 €)
        status = make_badge("Scénario A : baisse progressive → vendu à 11,00 €", SELL, WHITE, 17).to_edge(DOWN, buff=0.30)
        ca = polyline_from_pts(ax, [(0, 12.00), (1.8, 11.80), (3.4, 11.50), (4.8, 11.20), (5.5, 11.00)], color=INK)
        dot_a = Dot(ax.c2p(5.5, 11.00), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        self.play(FadeIn(status), run_time=0.5)
        self.play(Create(ca), run_time=2.0, rate_func=linear)
        self.play(FadeIn(dot_a, scale=1.5), run_time=0.45)
        self.wait(0.8)

        # Scénario B : gap baissier à 10,40 € -> plage sautée, titres conservés
        status_b = make_badge("Scénario B : gap à 10,40 € (< 10,80 €) → titres conservés", PETROL, WHITE, 16).to_edge(DOWN, buff=0.30)
        cb1 = polyline_from_pts(ax, [(0, 12.00), (1.9, 11.75), (3.5, 11.85), (4.5, 11.65)], color=INK)
        gap_arr = DashedLine(ax.c2p(4.6, 11.65), ax.c2p(4.9, 10.40), color=SELL, stroke_width=3.5)
        dot_b = Dot(ax.c2p(4.9, 10.40), radius=0.13, color=SELL).set_stroke(WHITE, 3)
        gap_lbl = make_badge("Ouverture 10,40 €", SELL, WHITE, 15).next_to(dot_b, RIGHT, buff=0.16)
        cb2 = polyline_from_pts(ax, [(4.9, 10.40), (7.4, 10.22), (10.0, 10.15)], color=SELL)

        self.play(FadeOut(ca), FadeOut(dot_a), Transform(status, status_b), run_time=0.65)
        self.play(Create(cb1), run_time=1.3, rate_func=linear)
        self.play(Create(gap_arr), FadeIn(dot_b, scale=1.5), FadeIn(gap_lbl), run_time=0.7)
        self.play(Create(cb2), run_time=1.2, rate_func=linear)
        self.wait(1.9)


SCENES_MAP = [
    ("Video01EtfLimite", "01_etf_limite.mp4"),
    ("Video02StlapPurge", "02_stlap_purge.mp4"),
    ("Video03TteStopFixe", "03_tte_stop_fixe.mp4"),
    ("Video04TteSuiveurDividende", "04_tte_suiveur_dividende.mp4"),
    ("Video05TteTactique", "05_tte_tactique.mp4"),
    ("Video06StmpaCassurePlage", "06_stmpa_cassure_plage.mp4"),
    ("Video07UbiPlageVente", "07_ubi_plage_vente.mp4"),
]


def render_all():
    os.makedirs("videos", exist_ok=True)
    script_file = os.path.abspath(__file__)
    script_stem = os.path.splitext(os.path.basename(script_file))[0]
    classes = [cls for cls, _ in SCENES_MAP]
    subprocess.run(
        ["manim", "-qm", "--fps", "30", script_file] + classes,
        check=True,
    )
    for cls, out_name in SCENES_MAP:
        expected = os.path.join("media", "videos", script_stem, "720p30", f"{cls}.mp4")
        if os.path.isfile(expected):
            video_in = expected
        else:
            matches = glob.glob(os.path.join("media", "videos", "**", f"{cls}.mp4"), recursive=True)
            if not matches:
                sys.exit(f"Fichier introuvable pour {cls}")
            video_in = matches[0]
        video_out = os.path.join("videos", out_name)
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", video_in,
                "-c:v", "libx264", "-crf", "24", "-preset", "medium",
                "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
                video_out,
            ],
            check=True,
        )
        size_kb = os.path.getsize(video_out) / 1024
        print(f"OK : {video_out} ({size_kb:.0f} Ko)")


if __name__ == "__main__":
    render_all()
