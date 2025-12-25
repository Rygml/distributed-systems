from prometheus_client import start_http_server, Gauge, Counter
import time
import random

soh_metric = Gauge('bess_soh_percent', 'State of Health of the battery', ['station'])
temp_metric = Gauge('bess_temperature_celsius', 'Battery temperature', ['station'])
cycles_metric = Counter('bess_cycles_total', 'Total charge/discharge cycles', ['station'])

stations = [f'BESS_Station_{i}' for i in range(1, 21)]

station_profiles = {
    s: {
        'soh': random.uniform(95.0, 100.0), 
        'aging_speed': random.uniform(0.05, 0.2),
        'base_temp': random.uniform(25.0, 35.0) 
    } for s in stations
}

def update_metrics():
    for station, profile in station_profiles.items():
    
        noise = random.uniform(0.5, 1.5)
        profile['soh'] -= profile['aging_speed'] * noise
        
        if profile['soh'] < 0: profile['soh'] = 0
        soh_metric.labels(station=station).set(profile['soh'])
        
        temp_fluctuation = random.uniform(-5.0, 8.0) 
        temp = profile['base_temp'] + temp_fluctuation
        temp_metric.labels(station=station).set(temp)

        if random.random() > 0.7:
            cycles_metric.labels(station=station).inc(1)

if __name__ == '__main__':

    start_http_server(8000)
    print("Метрики BESS Battery Health доступні на http://localhost:8000/metrics")
    while True:
        update_metrics()
        time.sleep(5)