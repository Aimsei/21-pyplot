"""
Module search_matching — Moteur de recherche hybride et scoring boîte blanche.

CŒUR ALGORITHMIQUE : seul module agrégeant les signaux des autres domaines.
Recherche hybride (vectorielle pgvector + lexicale BM25/pg_trgm), orchestration
en deux temps (questions passées puis experts), score déterministe et explicable.
"""
