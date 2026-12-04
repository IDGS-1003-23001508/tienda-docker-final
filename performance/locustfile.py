from locust import HttpUser, between, task


class ClienteTienda(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(3)
    def realizar_compra(self):
        self.client.post("/compra", json={"precio": 200, "descuento": 25})

    @task(2)
    def consultar_envio(self):
        self.client.get("/envio/600")

    @task(1)
    def verificar_salud(self):
        self.client.get("/health")
