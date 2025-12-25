import time
import random
from datetime import datetime, timedelta
from cassandra.cluster import Cluster
from cassandra.query import SimpleStatement
from cassandra.concurrent import execute_concurrent_with_args


CLUSTER_IP = ['127.0.0.1']
KEYSPACE = "bess_optimization"

def get_latency_stats(session, query, iterations=50):
    latencies = []
    for _ in range(iterations):
        start = time.time()
        session.execute(query)
        latencies.append((time.time() - start) * 1000)
    latencies.sort()
    avg = sum(latencies) / len(latencies)
    p95 = latencies[int(len(latencies) * 0.95)]
    p99 = latencies[int(len(latencies) * 0.99)]
    return avg, p95, p99

def setup_database(session):
    print("--- Етап 1: Проєктування схем (Варіант 10) ---")
    session.execute(f"CREATE KEYSPACE IF NOT EXISTS {KEYSPACE} WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 3}};")
    session.set_keyspace(KEYSPACE)


    session.execute("""
        CREATE TABLE IF NOT EXISTS bess_simple (
            device_id TEXT, timestamp TIMESTAMP, soc DOUBLE, grid_frequency DOUBLE, mode TEXT, 
            PRIMARY KEY (device_id, timestamp)
        );""")
    
    session.execute("""
        CREATE TABLE IF NOT EXISTS bess_hourly (
            device_id TEXT, bucket_hour TEXT, timestamp TIMESTAMP, soc DOUBLE, grid_frequency DOUBLE, mode TEXT, 
            PRIMARY KEY ((device_id, bucket_hour), timestamp)
        ) WITH CLUSTERING ORDER BY (timestamp DESC);""")

def generate_data(session):
    print("\n--- Етап 2: Генерація даних та Write Throughput (Таблиця 2) ---")
    device_id = "BESS_UNIT_001"
    start_time = datetime(2025, 10, 1)
    total_records = 1000000 
    
    prep_simple = session.prepare("INSERT INTO bess_simple (device_id, timestamp, soc, grid_frequency, mode) VALUES (?, ?, ?, ?, ?)")
    prep_hourly = session.prepare("INSERT INTO bess_hourly (device_id, bucket_hour, timestamp, soc, grid_frequency, mode) VALUES (?, ?, ?, ?, ?, ?)")
    
    data_simple, data_hourly = [], []
    current_soc = 80.0
    start_total = time.time()
    
    for i in range(1, total_records + 1):
        curr_time = start_time + timedelta(seconds=i)
        
        if 8 <= curr_time.hour <= 20:
            current_soc -= random.uniform(0.0001, 0.0005)
            mode = "discharge"
        else:
            current_soc += random.uniform(0.0001, 0.0003)
            mode = "charge"
        freq = random.normalvariate(50.0, 0.12)

        data_simple.append((device_id, curr_time, current_soc, freq, mode))
        data_hourly.append((device_id, curr_time.strftime("%Y-%m-%d-%H"), curr_time, current_soc, freq, mode))
        
        if i % 1000 == 0:
            execute_concurrent_with_args(session, prep_simple, data_simple)
            execute_concurrent_with_args(session, prep_hourly, data_hourly)
            data_simple, data_hourly = [], []
            if i % 200000 == 0: print(f"Прогрес: {i} записів завантажено...")

    end_total = time.time()
    total_time = end_total - start_total
    throughput = total_records / total_time
    print(f"РЕЗУЛЬТАТ ДЛЯ ТАБЛИЦІ 2:")
    print(f"Writes/sec: {throughput:.2f}")
    print(f"Avg Write Latency: {(total_time/total_records)*1000:.4f} ms")

def run_benchmarks(session):
    print("\n--- Етап 3: Результати для Таблиці 1 (Read Latency) ---")
    dev, hour = "BESS_UNIT_001", "2025-10-01-12"
    
    queries = [
        ("Simple", f"SELECT * FROM bess_simple WHERE device_id='{dev}' LIMIT 100"),
        ("Hourly", f"SELECT * FROM bess_hourly WHERE device_id='{dev}' AND bucket_hour='{hour}' LIMIT 100")
    ]
    
    print(f"{'Схема':<10} | {'Avg (ms)':<10} | {'P95 (ms)':<10} | {'P99 (ms)':<10}")
    print("-" * 50)
    for name, q in queries:
        avg, p95, p99 = get_latency_stats(session, q)
        print(f"{name:<10} | {avg:<10.2f} | {p95:<10.2f} | {p99:<10.2f}")

def setup_optimization(session):
    print("\n--- Етап 4: Результати для Таблиці 4 (Materialized Views) ---")
    session.execute("DROP MATERIALIZED VIEW IF EXISTS bess_freq_anomaly")
    session.execute("""
        CREATE MATERIALIZED VIEW bess_freq_anomaly AS
        SELECT device_id, bucket_hour, timestamp, grid_frequency, mode FROM bess_hourly
        WHERE grid_frequency IS NOT NULL AND device_id IS NOT NULL AND bucket_hour IS NOT NULL AND timestamp IS NOT NULL
        PRIMARY KEY ((device_id, bucket_hour), grid_frequency, timestamp)
        WITH CLUSTERING ORDER BY (grid_frequency DESC, timestamp DESC);
    """)
    print("Чекаємо 15 секунд на побудову MV...")
    time.sleep(15)

    q_no_mv = "SELECT * FROM bess_hourly WHERE device_id='BESS_UNIT_001' AND bucket_hour='2025-10-01-12' AND grid_frequency > 50.2 ALLOW FILTERING"
    q_mv = "SELECT * FROM bess_freq_anomaly WHERE device_id='BESS_UNIT_001' AND bucket_hour='2025-10-01-12' AND grid_frequency > 50.2"
    
    t_no_mv, _, _ = get_latency_stats(session, q_no_mv, 10)
    t_mv, _, _ = get_latency_stats(session, q_mv, 10)
    
    print(f"{'Запит':<25} | {'Latency (ms)':<15}")
    print("-" * 45)
    print(f"{'Without MV (Filtering)':<25} | {t_no_mv:.2f}")
    print(f"{'With MV':<25} | {t_mv:.2f}")
    print(f"Improvement (Speedup): {t_no_mv/t_mv:.1f}x")

def main():
    cluster = Cluster(CLUSTER_IP)
    try:
        session = cluster.connect()
        setup_database(session)
        generate_data(session)
        run_benchmarks(session)
        setup_optimization(session)
        print("\n--- Етап 5: Останній крок для Таблиці 3 ---")
        print(f"Виконайте в командному рядку ОС: nodetool tablestats {KEYSPACE}.bess_hourly")
    finally:
        cluster.shutdown()

if __name__ == "__main__":
    main()