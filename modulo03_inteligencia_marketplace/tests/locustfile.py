"""
Testes de Carga - Locust

Performance testing para a API de consolidação.

Uso:
    locust -f tests/locustfile.py --host=http://localhost:8000

Ou via linha de comando sem UI:
    locust -f tests/locustfile.py --host=http://localhost:8000 --headless -u 10 -r 2 --run-time 1m
"""

from locust import HttpUser, task, between
import random


class APIUser(HttpUser):
    """
    Usuário simulado da API

    Simula comportamento real de uso da API.
    """

    wait_time = between(1, 5)  # Espera 1-5 segundos entre requisições

    def on_start(self):
        """Login ao iniciar"""
        self.token = None
        self.login()

    def login(self):
        """Realiza login e obtém token"""
        response = self.client.post(
            "/auth/login", params={"username": "admin", "password": "admin123"}
        )

        if response.status_code == 200:
            self.token = response.json()["access_token"]

    @task(5)
    def health_check(self):
        """Health check - mais frequente"""
        self.client.get("/health")

    @task(3)
    def listar_produtos(self):
        """Lista produtos"""
        if self.token:
            self.client.get("/produtos", headers={"Authorization": f"Bearer {self.token}"})

    @task(3)
    def buscar_produtos(self):
        """Busca semântica"""
        if self.token:
            queries = ["smartphone", "notebook", "fone", "mouse", "teclado"]
            query = random.choice(queries)

            self.client.post(
                "/buscar",
                headers={"Authorization": f"Bearer {self.token}"},
                json={"query": query, "n_resultados": 10},
            )

    @task(2)
    def matching_marketplace(self):
        """Matching com marketplace"""
        if self.token:
            produtos = [
                {"titulo": "Smartphone Samsung", "preco": 1500.0, "marketplace": "shopee"},
                {"titulo": "Notebook Dell", "preco": 3000.0, "marketplace": "shopee"},
                {"titulo": "Fone JBL", "preco": 250.0, "marketplace": "mercado_livre"},
            ]

            produto = random.choice(produtos)

            self.client.post(
                "/matching",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "titulo_produto": produto["titulo"],
                    "preco_marketplace": produto["preco"],
                    "marketplace": produto["marketplace"],
                    "margem_minima": 0.15,
                },
            )

    @task(2)
    def matching_visual(self):
        """Matching visual"""
        if self.token:
            # URLs de exemplo (simuladas)
            urls = [
                "https://example.com/smartphone.jpg",
                "https://example.com/notebook.jpg",
                "https://example.com/fone.jpg",
            ]

            self.client.post(
                "/matching-visual",
                headers={"Authorization": f"Bearer {self.token}"},
                json={"url_imagem": random.choice(urls), "threshold": 70, "top_k": 5},
            )

    @task(1)
    def estatisticas(self):
        """Obtém estatísticas"""
        if self.token:
            self.client.get("/estatisticas", headers={"Authorization": f"Bearer {self.token}"})

    @task(1)
    def listar_categorias(self):
        """Lista categorias"""
        marketplaces = ["shopee", "mercado_livre"]
        self.client.get(f"/categorias/{random.choice(marketplaces)}")


class HeavyUser(HttpUser):
    """
    Usuário pesado - faz muitas requisições

    Simula carga intensa para testar limites.
    """

    wait_time = between(0.5, 1)

    def on_start(self):
        self.token = None
        response = self.client.post(
            "/auth/login", params={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            self.token = response.json()["access_token"]

    @task(10)
    def health_check_rapido(self):
        """Health check rápido"""
        self.client.get("/health")

    @task(5)
    def busca_intensiva(self):
        """Muitas buscas"""
        if self.token:
            for _ in range(5):
                self.client.post(
                    "/buscar",
                    headers={"Authorization": f"Bearer {self.token}"},
                    json={"query": "smartphone", "n_resultados": 5},
                )


# Configurações de teste
"""
# Teste de carga leve (smoke test)
locust -f tests/locustfile.py --host=http://localhost:8000 -u 5 -r 1 --run-time 2m --headless

# Teste de carga média
locust -f tests/locustfile.py --host=http://localhost:8000 -u 50 -r 5 --run-time 5m --headless

# Teste de stress
locust -f tests/locustfile.py --host=http://localhost:8000 -u 200 -r 20 --run-time 10m --headless

# Teste de pico (spike)
locust -f tests/locustfile.py --host=http://localhost:8000 -u 100 -r 50 --run-time 2m --headless
"""
