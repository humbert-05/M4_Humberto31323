#!/usr/bin/env python3
"""
🌱 SIMULADOR DE IoT - MONITORIZAÇÃO DE ESTUFA
VERSÃO: Telemetria completa com alertas específicos
CARACTERÍSTICAS:
- Telemetria constante para ThingsBoard
- Ciclo: 2 normais + 1 crítico (repetir)
- Alertas críticos variados: Temperatura, Solo, CO2, pH
- Tópico fixo: humberto/estufa/2026
"""

import paho.mqtt.client as mqtt
import json
import time
import random
import sys

class EstufaSimulator:
    def __init__(self):
        # Configuração MQTT FIXA (não alterar)
        self.broker = "broker.hivemq.com"
        self.port = 1883
        self.telemetry_topic = "humberto/estufa/2026"  # TÓPICO FIXO
        
        # Controle do sistema
        self.executando = True
        self.intervalo_envio = 10  # segundos
        self.ciclo = 0
        self.posicao_ciclo = 0  # 0,1,2 (2+1)
        
        # Estatísticas
        self.estatisticas = {
            "envios": 0,
            "normais": 0,
            "criticos": 0,
            "inicio": time.strftime("%H:%M:%S")
        }
        
        # Faixas normais para todos os ciclos
        self.faixas_normais = {
            "temperature": (20.0, 25.0),        # 20-25°C (Ciclos 1 e 2)
            "humidity": (45.0, 65.0),          # 45-65%
            "soil_moisture": (40.0, 60.0),     # 40-60% (Ciclos 1 e 2)
            "soil_temperature": (22.0, 26.0),  # 22-26°C
            "ph": (6.0, 7.0),                  # 6.0-7.0
            "co2": (400, 5000),                # 400-5000 ppm (ALTERADO)
            "light_intensity": (0, 1200)       # 0-1200 lux (ALTERADO)
        }
        
        # Tipos de alerta crítico (Ciclo 3 - aleatório)
        self.tipos_alerta = [
            "TEMPERATURA_ALTA",    # > 35°C
            "SOLO_SECO",           # < 20%
            "CO2_ELEVADO",         # > 5000 ppm (ajustado para >5000)
            "PH_CRITICO"           # < 5.0 ou > 8.0
        ]
        
        # Configurar cliente MQTT
        self.client = None
        self.conectar_mqtt()
    
    def on_connect(self, client, userdata, flags, rc):
        """Callback de conexão MQTT"""
        if rc == 0:
            print(f"✅ Conectado ao broker MQTT {self.broker}:{self.port}")
        else:
            print(f"❌ Falha na conexão. Código: {rc}")
            sys.exit(1)
    
    def conectar_mqtt(self):
        """Configurar e conectar cliente MQTT"""
        try:
            client_id = f"estufa_sim_{random.randint(1000, 9999)}"
            self.client = mqtt.Client(client_id=client_id, clean_session=True)
            
            # Configurar callback de conexão
            self.client.on_connect = self.on_connect
            
            # Conectar
            self.client.connect(self.broker, self.port, keepalive=60)
            
            # Iniciar loop em thread separada
            self.client.loop_start()
            time.sleep(2)  # Dar tempo para conexão
            
        except Exception as e:
            print(f"💥 Erro ao conectar ao MQTT: {e}")
            sys.exit(1)
    
    def gerar_valor_normal(self, sensor):
        """Gerar valores normais dentro das faixas seguras"""
        min_val, max_val = self.faixas_normais[sensor]
        
        if sensor in ["temperature", "humidity", "soil_moisture", "soil_temperature", "ph"]:
            return round(random.uniform(min_val, max_val), 1)
        elif sensor == "co2":
            return random.randint(min_val, max_val)  # 400-5000
        elif sensor == "light_intensity":
            return random.randint(min_val, max_val)  # 0-1200
        else:
            return 0
    
    def gerar_dados_normais(self):
        """Gerar dados normais (Ciclos 1 e 2)"""
        dados = {}
        # Gerar TODOS os sensores (telemetria completa)
        for sensor in self.faixas_normais.keys():
            dados[sensor] = self.gerar_valor_normal(sensor)
        dados["Tipo de Alarme"] = "NORMAL"
        return dados
    
    def gerar_dados_criticos(self):
        """Gerar dados críticos (Ciclo 3) com alerta aleatório"""
        dados = {}
        
        # Primeiro gerar valores normais para todos os sensores
        for sensor in self.faixas_normais.keys():
            dados[sensor] = self.gerar_valor_normal(sensor)
        
        # Escolher aleatoriamente um tipo de alerta
        tipo_alerta = random.choice(self.tipos_alerta)
        
        if tipo_alerta == "TEMPERATURA_ALTA":
            # Temperatura do Solo Alta (> 35°C) - CORRIGIDO
            temp_solo_critica = round(random.uniform(36.0, 42.0), 1)
            dados["soil_temperature"] = temp_solo_critica  
            dados["Tipo de Alarme"] = "CRITICAL"
            descricao = "Temperatura do Solo CRÍTICA (>35°C)"
            
        elif tipo_alerta == "SOLO_SECO":
            solo_critico = round(random.uniform(10.0, 19.9), 1)
            dados["soil_moisture"] = solo_critico
            dados["ALARM_SOIL_DRY"] = solo_critico
            dados["Tipo de Alarme"] = "CRITICAL"
            descricao = "Solo SECO CRÍTICO (<20%)"
            
        elif tipo_alerta == "CO2_ELEVADO":
            co2_critico = random.randint(5001, 8000)
            dados["co2"] = co2_critico
            dados["ALARM_HIGH_CO2"] = co2_critico
            dados["Tipo de Alarme"] = "CRITICAL"
            descricao = "CO₂ ELEVADO (>5000ppm)"
            
        elif tipo_alerta == "PH_CRITICO":
            if random.choice([True, False]):
                ph_critico = round(random.uniform(3.5, 4.9), 1)
                dados["ph"] = ph_critico
                dados["ALARM_LOW_PH"] = ph_critico
                descricao = "pH ÁCIDO CRÍTICO (<5.0)"
            else:
                ph_critico = round(random.uniform(8.1, 9.5), 1)
                dados["ph"] = ph_critico
                dados["ALARM_HIGH_PH"] = ph_critico
                descricao = "pH ALCALINO CRÍTICO (>8.0)"
            
            dados["Tipo de Alarme"] = "CRITICAL"
        
        return dados, tipo_alerta, descricao
    
    def gerar_dados_ciclo(self):
        """Gerar dados baseados na posição do ciclo (2+1)"""
        # Determinar tipo de envio baseado no ciclo
        if self.posicao_ciclo in [0, 1]:  # Ciclos 1 e 2: NORMAIS
            dados = self.gerar_dados_normais()
            tipo = "NORMAL"
            descricao = "Dados normais"
            self.estatisticas["normais"] += 1
        else:  # Ciclo 3: CRÍTICO (aleatório)
            dados, tipo_alerta, descricao = self.gerar_dados_criticos()
            tipo = "CRITICAL"
            self.estatisticas["criticos"] += 1
        
        # Atualizar posição do ciclo (0,1,2,0,1,2...)
        self.posicao_ciclo = (self.posicao_ciclo + 1) % 3
        
        return dados, tipo, descricao
    
    def enviar_telemetria(self, dados):
        """Enviar telemetria completa via MQTT"""
        try:
            # Converter para JSON (PAYLOAD COMPLETO)
            payload = json.dumps(dados)
            
            # Publicar no tópico FIXO
            result = self.client.publish(self.telemetry_topic, payload, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                return True
            else:
                print(f"   ❌ Falha no envio MQTT: código {result.rc}")
                return False
                
        except Exception as e:
            print(f"   💥 Erro ao enviar telemetria: {e}")
            return False
    
    def mostrar_estatisticas(self):
        """Mostrar estatísticas do sistema"""
        print("\n" + "="*70)
        print("📊 ESTATÍSTICAS DO SIMULADOR")
        print("="*70)
        print(f"⏰ Início: {self.estatisticas['inicio']}")
        print(f"📨 Total de envios: {self.estatisticas['envios']}")
        print(f"✅ Normais: {self.estatisticas['normais']} ({self.estatisticas['normais']/max(1, self.estatisticas['envios'])*100:.1f}%)")
        print(f"🚨 Críticos: {self.estatisticas['criticos']} ({self.estatisticas['criticos']/max(1, self.estatisticas['envios'])*100:.1f}%)")
        print(f"🎯 Ciclo: 2 normais + 1 crítico")
        print(f"📡 Tópico: {self.telemetry_topic} (FIXO)")
        print(f"⏱️  Intervalo: {self.intervalo_envio}s")
        print("="*70)
    
    def loop_principal(self):
        """Loop principal de geração de dados"""
        print("\n" + "="*70)
        print("🚀 SIMULADOR IoT - MONITORIZAÇÃO DE ESTUFA")
        print("="*70)
        print("📡 Conectando ao broker MQTT...")
        print("🔄 Iniciando telemetria constante...")
        print(f"🎯 Ciclo: 2 NORMAIS + 1 CRÍTICO (repetir)")
        print(f"📊 Alertas críticos: Temperatura, Solo, CO2, pH (aleatório)")
        print(f"📡 Tópico: {self.telemetry_topic} (NÃO ALTERAR)")
        print(f"⏱️  Intervalo: {self.intervalo_envio} segundos")
        print("="*70)
        
        try:
            while self.executando:
                self.ciclo += 1
                
                print(f"\n🔄 CICLO {self.ciclo}")
                print("-"*40)
                
                # Determinar posição no ciclo
                posicao = self.posicao_ciclo + 1  # 1, 2 ou 3
                if posicao in [1, 2]:
                    print(f"🎲 Posição: {posicao}º/3 (NORMAL)")
                else:
                    print(f"🎲 Posição: {posicao}º/3 (CRÍTICO - Alerta Aleatório)")
                
                # Gerar dados baseados no ciclo
                dados, tipo, descricao = self.gerar_dados_ciclo()
                
                # Mostrar dados gerados (PAYLOAD COMPLETO)
                print(f"🌡️  Temperatura: {dados['temperature']}°C")
                print(f"💧 Humidade: {dados['humidity']}%")
                print(f"🏜️  Humidade Solo: {dados['soil_moisture']}%")
                print(f"🔥 Temp. Solo: {dados['soil_temperature']}°C")
                print(f"⚗️  pH: {dados['ph']}")
                print(f"💨 CO₂: {dados['co2']} ppm")
                print(f"💡 Intensidade Luz: {dados['light_intensity']} lux")
                print(f"🚨 Tipo de Alarme: {dados['Tipo de Alarme']}")
                
                if tipo == "CRITICAL":
                    print(f"🔔 Detalhe: {descricao}")
                    
                    # Indicar ação do Node-RED
                    if "Temperatura" in descricao or "Solo SECO" in descricao:
                        print("💡 Node-RED: Deve enviar ON para projeto/humberto/bomba")
                
                # Enviar telemetria via MQTT
                print(f"\n📤 Enviando para {self.telemetry_topic}...")
                if self.enviar_telemetria(dados):
                    print("✅ Telemetria enviada com sucesso!")
                    self.estatisticas["envios"] += 1
                else:
                    print("❌ Falha no envio da telemetria")
                
                # Mostrar estatísticas a cada 10 ciclos
                if self.ciclo % 10 == 0:
                    self.mostrar_estatisticas()
                
                # Aguardar próximo ciclo
                print(f"\n⏳ Aguardando {self.intervalo_envio} segundos...")
                for i in range(self.intervalo_envio * 2):  # Checar a cada 0.5s
                    if not self.executando:
                        break
                    time.sleep(0.5)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Interrupção recebida. Encerrando...")
            self.executando = False
    
    def iniciar(self):
        """Iniciar simulador"""
        try:
            # Iniciar loop principal
            self.loop_principal()
            
        except Exception as e:
            print(f"\n💥 Erro no simulador: {e}")
        
        finally:
            # Encerrar
            self.executando = False
            if self.client:
                self.client.loop_stop()
                self.client.disconnect()
            
            print("\n" + "="*70)
            print("👋 SIMULADOR ENCERRADO")
            self.mostrar_estatisticas()
            print("="*70)

# Executar
if __name__ == "__main__":
    simulador = EstufaSimulator()
    simulador.iniciar()