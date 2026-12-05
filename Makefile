# ============================================================
# Makefile — Commandes de développement et déploiement
# ============================================================

.PHONY: help up down build logs test clean restart ps health

help: ## Affiche cette aide
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

up: ## Lance toute l'architecture (build + démarrage)
	docker compose up --build -d

down: ## Arrête et supprime les conteneurs
	docker compose down

build: ## Build les images sans démarrer
	docker compose build

logs: ## Affiche les logs de tous les services
	docker compose logs -f

logs-backend: ## Logs du backend uniquement
	docker compose logs -f backend

ps: ## État des conteneurs
	docker compose ps

health: ## Vérifie la santé de l'API
	@curl -s http://localhost:8080/api/v1/health | python3 -m json.tool

test: ## Lance les tests unitaires backend
	cd backend && source .venv/bin/activate && pytest tests/ -v

test-acl: ## Lance uniquement les tests d'isolation ACL
	cd backend && source .venv/bin/activate && pytest tests/test_acl_isolation.py -v

audit: ## Audite la configuration (schémas + secrets)
	./scripts/audit_config.sh

restart: ## Redémarre tous les services
	docker compose restart

clean: ## Supprime conteneurs, volumes et images (DESTRUCTIF)
	docker compose down -v --rmi local
