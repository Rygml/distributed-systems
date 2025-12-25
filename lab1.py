import json
import random
import datetime

# --- КОНФІГУРАЦІЯ ВАРІАНТУ 10 ---
NUM_DEVICES = 8  # Кількість батарейних накопичувачів 
DEVICE_PREFIX = "BESS" 
LOCATIONS = [
    (49.842957, 24.031592), # Львів
    (50.4501, 30.5234),     # Київ
    (46.4825, 30.7233),     # Одеса
    (48.4647, 35.0462)      # Дніпро
]

# Діапазони значень згідно з Варіантом 10 [cite: 1050, 1058, 1059, 1060]
POWER_RANGE = (-50000.0, 50000.0) 
EFFICIENCY_RANGE = (85.0, 95.0)   
SOC_RANGE = (10.0, 90.0)          
FREQUENCY_RANGE = (49.8, 50.2)    
MODES = ["frequency_regulation", "peak_shaving", "arbitrage", "backup"]

def generate_bess_data(i):
    
    soc = round(random.uniform(*SOC_RANGE), 1)
    mode = random.choice(MODES)
    
    if mode == "charging":
        power = round(random.uniform(POWER_RANGE[0], 0), 2)  
    elif mode == "discharging":
        power = round(random.uniform(0, POWER_RANGE[1]), 2) 
    else:
        power = 0.0
        
    freq = round(random.uniform(*FREQUENCY_RANGE), 2)
    
    lat, lon = random.choice(LOCATIONS)

    return {
        "device_id": f"{DEVICE_PREFIX}_{i+1:03d}",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'),
        "power_output": power,                      # Потужність (кВт) [cite: 1050]
        "efficiency": round(random.uniform(*EFFICIENCY_RANGE), 1),
        "temperature": round(random.uniform(15.0, 35.0), 1),
        "voltage": round(random.uniform(800.0, 1500.0), 1),
        "current": round(random.uniform(100.0, 5000.0), 1),
        "status": random.choice(["charging", "discharging", "idle", "maintenance"]),
        "location": {
            "lat": lat,
            "lon": lon
        },
        "maintenance_hours": random.randint(5000, 20000),
        
        "soc": soc,                                 
        "grid_frequency": freq,                     
        "mode": mode,                               
        "reserved": "padding" * 15                  
    }

# Приклад генерації даних для 3 пристроїв
if __name__ == '__main__':
    print("# A.1 Генератор даних варіанту (Python)")
    print(generate_bess_data)
    print("\n# A.3 Приклад згенерованих даних (3 записи)")

    for i in range(3):
        if i == 0:
            data = generate_bess_data(i)
            data["mode"] = "frequency_regulation"
            data["soc"] = 55.0
            data["grid_frequency"] = 49.85 
            data["power_output"] = 45000.0 
        
        elif i == 1:
            data = generate_bess_data(i)
            data["mode"] = "arbitrage"
            data["soc"] = 85.2
            data["power_output"] = -48000.0 
        
        else:
            data = generate_bess_data(i)
            data["mode"] = "backup"
            data["status"] = "maintenance"
            data["soc"] = 90.0 # Готовність до роботи
            
        print(json.dumps(data, indent=2))
        print("-" * 20)
