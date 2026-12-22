---
layout: publication
title: Proximal Splitting Methods for Hybrid Differentiable Models
selected: true
tldr: >-
  We link operator-splitting solvers with unrolled neural networks to design
  principled hybrid models for physical systems. The framework unifies existing
  architectures and guides new models for fluid dynamics.
authors: A.-R. Mezidi, J. Patracone and A. Habrard
supervised_authors:
  - abdel-rahim-mezidi
publication: icml
hal: https://hal.science/hal-05647774
year: 2026
doi:
image: True
grants:
  - 2023_unikpiml
  - 2024_unikpiml
  - 2025_monalisa
  - 2024_melissa
research: [physics, deepLearning]
nobib: True
nopdf: True
---



Operator splitting methods are at the foundation of many numerical solvers for partial differential equations. In parallel, unrolled and hybrid learning-based architectures have been introduced to enhance classical solvers, but their design is rarely linked to the underlying problem structure. In this work, we propose a unifying framework that explicitly links operator splitting algorithms from optimization with unrolled hybrid architectures. We show that each operator splitting scheme naturally defines an unrolled architecture, which recovers a wide range of existing plug-and-play and hybrid models as special cases. Using this framework, we design new unrolled hybrid architectures and validate them on benchmark fluid dynamics simulations, where they achieve improved accuracy and stability.
