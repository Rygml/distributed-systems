from cassandra.cluster import Cluster
from cassandra.query import BatchStatement
from datetime import datetime, timedelta, timezone
import random
import uuid


KEYSPACE = 'bess_monitoring'
CONTACT_POINTS = ['127.0.0.1']
NUM_DEVICES = 8
READINGS_PER_HOUR = 10 
HOURS = 24 
TOTAL_READINGS = NUM_DEVICES * READINGS_PER_HOUR * HOURS # 1920 записів

# Діапазони значень BESS (Варіант 10)
SOC_RANGE = (10.0, 90.0)
FREQUENCY_RANGE = (49.8, 50.2)
MODES = ["frequency_regulation", "peak_shaving", "arbitrage", "backup"]


DEVICE_IDS = [f"BESS_{i+1:03d}" for i in range(NUM_DEVICES)]


def generate_reading(device_id, current_time):
    """Генерує одне реалістичне показання BESS."""
    
    mode = random.choice(MODES)
    soc = round(random.uniform(*SOC_RANGE), 1)
    freq = round(random.uniform(*FREQUENCY_RANGE), 2)
    temp = round(random.uniform(15.0, 35.0), 1)
    

    if mode == "frequency_regulation" and freq < 49.9:
        power = round(random.uniform(10000.0, 50000.0), 2)  
    elif mode == "arbitrage" and soc < 80:
        power = round(random.uniform(-50000.0, -10000.0), 2) 
    else:
        power = round(random.uniform(-5000.0, 5000.0), 2) 
    
    return {
        'bess_id': device_id,
        'timestamp': current_time,
        'soc': soc,
        'power_output': power,
        'temperature': temp,
        'grid_frequency': freq,
        'mode': mode
    }


def execute_analysis(session):
    """Виконує аналіз за Підваріантом Б (Порівняння двох BESS)."""
    
    print("\n--- АНАЛІЗ: ПІДВАРІАНТ Б (ПОРІВНЯННЯ) ---")
    

    bess_1_id = DEVICE_IDS[0] # BESS_001
    bess_2_id = DEVICE_IDS[1] # BESS_002

    query_bess1 = session.prepare(f"SELECT AVG(power_output) AS avg_power, COUNT(*) AS count FROM {KEYSPACE}.readings_by_bess WHERE bess_id = ?")
    

    rows1 = session.execute(query_bess1, [bess_1_id])
    rows2 = session.execute(query_bess1, [bess_2_id])

    avg_power_1 = rows1[0].avg_power if rows1 and rows1[0].avg_power is not None else 0.0
    count_1 = rows1[0].count
    
    avg_power_2 = rows2[0].avg_power if rows2 and rows2[0].avg_power is not None else 0.0
    count_2 = rows2[0].count

    print(f"BESS 1 ({bess_1_id}): Середня потужність = {avg_power_1:.2f} кВт ({count_1} записів)")
    print(f"BESS 2 ({bess_2_id}): Середня потужність = {avg_power_2:.2f} кВт ({count_2} записів)")
    
    if avg_power_1 > avg_power_2:
        conclusion = f"BESS {bess_1_id} демонструє вищу середню потужність (розряду), що може вказувати на його активніше використання в режимі Frequency Regulation або Arbitrage."
    elif avg_power_2 > avg_power_1:
        conclusion = f"BESS {bess_2_id} демонструє вищу середню потужність, що вказує на його більшу залученість у процеси розряду/заряду."
    else:
        conclusion = "Середні показники потужності для обох BESS приблизно однакові."
        
    print(f"\nКороткий висновок: {conclusion}")
    print("---------------------------------------")


def main():
    cluster = None
    try:
        cluster = Cluster(CONTACT_POINTS)
        session = cluster.connect()
        
        print(f"--- 1. Підключення та створення KEYSPACE ({KEYSPACE}) ---")
        session.execute(f"CREATE KEYSPACE IF NOT EXISTS {KEYSPACE} WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}")
        session.set_keyspace(KEYSPACE)


        prep_bess = session.prepare(
            f"INSERT INTO {KEYSPACE}.readings_by_bess (bess_id, timestamp, soc, power_output, temperature, grid_frequency, mode) VALUES (?, ?, ?, ?, ?, ?, ?)"
        )
        prep_mode = session.prepare(
            f"INSERT INTO {KEYSPACE}.readings_by_mode (mode, bess_id, timestamp, power_output) VALUES (?, ?, ?, ?)"
        )
        
        print(f"--- 2. Генерація та пакетна вставка {TOTAL_READINGS} записів за 24 години ---")
        
        batch = BatchStatement()
        start_time = datetime.now(timezone.utc)
        
        for i in range(TOTAL_READINGS):
            device_id = DEVICE_IDS[i % NUM_DEVICES]
            current_time = start_time + timedelta(seconds=i * (3600 / READINGS_PER_HOUR))
            
            reading = generate_reading(device_id, current_time)
            

            batch.add(prep_bess, (
                reading['bess_id'], reading['timestamp'], reading['soc'], reading['power_output'], 
                reading['temperature'], reading['grid_frequency'], reading['mode']
            ))
            

            batch.add(prep_mode, (
                reading['mode'], reading['bess_id'], reading['timestamp'], reading['power_output']
            ))
            

            if (i + 1) % 20 == 0:
                session.execute(batch)
                batch = BatchStatement()

        if batch: session.execute(batch) 

        print(f"--- Вставка завершена. Вставлено {TOTAL_READINGS} записів (x2) ---")
        

        execute_analysis(session)
        
    except Exception as e:
        print(f"Помилка виконання: {e}")
    finally:
        if cluster:
            cluster.shutdown()

if __name__ == '__main__':
    main()