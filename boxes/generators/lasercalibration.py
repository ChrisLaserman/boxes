# Copyright (C) 2026 Chris (ChrisLaserman)
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.

import math

from boxes import *


class LaserCalibration(Boxes):
    """Measure kerf and effective material thickness in one cut"""

    description = """Everything on this sheet is drawn at its nominal size with
no burn correction, whatever burn is set to.

**Kerf test:** a row of numbered squares filling a rectangular window.
Neighbouring squares share one cut line. After cutting, keep the squares in
order and the right way up, push them all to the left end of the window and
measure the gap at the right end. A row of n squares takes n + 1 cuts (one
between each pair of neighbours and one at each end), so
kerf = gap / (n + 1) and the burn setting to use is half of that. Measuring
one wide gap spreads the measuring error over all the cuts.

**Thickness gauge:** a comb of notches labelled with their drawn width.
Slide a scrap of your sheet into them and note the label of the tightest
notch it still goes into. The real slot width is the label plus one kerf.

Feed both results into `scripts/calibrate` to write them into
machine_profile.yaml.
"""

    ui_group = "Part"

    def __init__(self) -> None:
        Boxes.__init__(self)
        # The reference rectangle would only be one more piece to cut
        self.argparser.set_defaults(reference=0)
        self.argparser.add_argument(
            "--squares", action="store", type=int, default=10,
            help="number of squares in the kerf test")
        self.argparser.add_argument(
            "--square", action="store", type=float, default=20.0,
            help="size of the kerf test squares in mm")
        self.argparser.add_argument(
            "--gauge_min", action="store", type=float, default=2.4,
            help="narrowest notch of the thickness gauge in mm")
        self.argparser.add_argument(
            "--gauge_max", action="store", type=float, default=3.4,
            help="widest notch of the thickness gauge in mm")
        self.argparser.add_argument(
            "--gauge_step", action="store", type=float, default=0.05,
            help="width increase between notches in mm")
        self.argparser.add_argument(
            "--gauge_rows", action="store", type=int, default=1,
            help="number of pieces to split the thickness gauge into")

    def gaugeWidths(self):
        n = int(round((self.gauge_max - self.gauge_min) / self.gauge_step)) + 1
        return [self.gauge_min + i * self.gauge_step for i in range(n)]

    def gauge(self, widths, move=None):
        gap, depth, h = 6.0, 12.0, 25.0
        l = gap + sum(w + gap for w in widths)

        if self.move(l, h, move, True):
            return

        font = {"fontsize": 2.5, "align": "center", "color": Color.ETCHING}
        x = l - gap
        for w in widths:
            self.text(f"{w:.2f}", x - w / 2, h - depth - 4, **font)
            x -= w + gap
        self.text("thickness gauge (drawn width, mm)", l / 2, 3, **font)

        self.moveTo(0, 0)
        self.polyline(l, 90, h, 90)
        # notches along the top edge, right to left
        for w in widths:
            self.polyline(gap, 90, depth, -90, w, -90, depth, 90)
        self.polyline(gap, 90, h, 90)

        self.move(l, h, move)

    @restore
    @holeCol
    def dividers(self, x, y):
        """Cut lines shared by neighbouring squares"""
        s = self.square
        self.moveTo(x, y, 90)
        for i in range(1, self.squares):
            self.moveTo(0, -s)
            self.edge(s)
            self.moveTo(-s, 0)

    def kerfTest(self, move=None):
        n, s = self.squares, self.square
        margin = 10.0
        l, h = n * s + 2 * margin, s + 2 * margin + 5

        if self.move(l, h, move, True):
            return

        font = {"fontsize": 3, "align": "center", "color": Color.ETCHING}
        self.text(f"Push squares left, measure gap at right. Kerf = gap / {n + 1}",
                  l / 2, 5, **font)
        y = margin + 5
        for i in range(n):
            self.text(str(i + 1), margin + (i + 0.5) * s, y + s / 2 - 2.5,
                      **{**font, "fontsize": 5})
        # The dividers are on the inner cut layer, so they are cut while the
        # squares are still held by the window, which is an outer cut.
        self.dividers(margin, y)
        self.rectangularHole(l / 2, y + s / 2, n * s, s, color=Color.OUTER_CUT)
        self.moveTo(0, 0)
        self.polyline(l, 90, h, 90, l, 90, h, 90)

        self.move(l, h, move)

    def render(self):
        if self.squares < 1:
            raise ValueError("The kerf test needs at least one square")
        if self.gauge_rows < 1:
            raise ValueError("The thickness gauge needs at least one row")
        self.burn = 0.0
        self.kerfTest(move="up")
        widths = self.gaugeWidths()
        per_row = math.ceil(len(widths) / self.gauge_rows)
        for i in range(0, len(widths), per_row):
            self.gauge(widths[i:i + per_row], move="up")
