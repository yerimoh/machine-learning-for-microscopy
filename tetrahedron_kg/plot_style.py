"""Shared Matplotlib publication styling for Materials Tetrahedron KG figures.

Always keeps tick direction inside ("in") and applies consistent bold typography.
"""

import matplotlib.pyplot as plt


def set_font(size=20, family="Arial", weight="bold"):
    plt.rcParams.update({
        "xtick.labelsize": size,
        "ytick.labelsize": size,
        "axes.labelsize": size,
        "axes.titlesize": size,
        "font.size": size,
        "legend.title_fontsize": size,
        "legend.fontsize": size,
        "figure.titlesize": size,
        "font.family": family,
        "font.weight": weight,
        "axes.labelweight": weight,
        "axes.titleweight": weight,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "mathtext.fontset": "custom",
        "mathtext.rm": family,
        "mathtext.it": f"{family}:italic",
        "mathtext.bf": f"{family}:bold",
    })
