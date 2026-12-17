"""Visualizations of Colorado's contests and risk-limiting audits.

Written 2026-12-09 for the visualization plan. `auditviz.reach` builds the Audit reach page;
the other modules are shared pieces (data loading, geometry, palette, rendering, third-party
JavaScript). The scripts ``scripts/build_site.py`` and ``scripts/build_reach.py`` call them
and write self-contained HTML plus a PNG preview into the output folder (`auditviz.data.OUT`). The data files they read (`auditviz.data.DATA_DIR`) come from
the analysis pipeline (not yet public).
"""
