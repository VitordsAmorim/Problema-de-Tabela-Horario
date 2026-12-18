"""Identidade explícita do motor e da compilação nas campanhas temporais."""


def conferir_motor(plano: dict, *, binario: bool = False) -> None:
    motor = plano.get("motor_brkga", "python")
    if motor not in {"python", "api_cpp"}:
        raise ValueError("Motor BRKGA desconhecido")
    genes = plano.get("genes_por_aula", 2)
    revisao = plano.get("decisoes_experimentais", {}).get("revisao_comp05")
    if revisao is not None:
        if (plano.get("problema") != "itc2007_cbctt" or plano.get("metodo") != "brkga"
                or not plano.get("protocolo_iccsa") or genes != 1 or motor != "api_cpp"
                or plano.get("espaco_parametros", "padrao") != "padrao"
                or revisao["rcl_tamanho"] != [3, 8]):
            raise ValueError("Revisão comp05 exclusiva do BRKGA ICCSA ITC de uma chave")
        for cfg in plano["configuracoes"]:
            rcl = cfg["parametros"].get("rcl_tamanho", 3)
            if type(rcl) is not int or not 3 <= rcl <= 8:
                raise ValueError("Revisão comp05 exige RCL inteira de 3 a 8")
    if plano.get("metodo") == "brkga":
        if type(genes) is not int or genes not in {1, 2}:
            raise ValueError("BRKGA exige um ou dois genes por aula")
        if plano["problema"] == "itc2007_cbctt":
            from timetable.solver.brkga.itc2007 import decodificador_itc

            if ("genes_por_aula" not in plano or "motor_brkga" not in plano
                    or plano.get("decodificador_brkga") != decodificador_itc(genes).versao):
                raise ValueError("Plano BRKGA ITC incompatível: declare genes, versão e motor. "
                                 "Planos anteriores exigem a revisão histórica.")
            if genes == 2 and motor != "api_cpp":
                raise ValueError("O BRKGA ITC com duas chaves exige a API C++")
            if plano.get("espaco_parametros") in {"brkga_api_ufes", "brkga_api_ufes_uma_chave"}:
                raise ValueError("O espaço BRKGA UFES não pertence ao ITC")
    if motor == "api_cpp":
        if plano["metodo"] != "brkga" or plano["problema"] not in {"ufes", "itc2007_cbctt"}:
            raise ValueError("API C++ exige BRKGA UFES ou ITC")
        if any(type(s) is not int or not 0 < s < 2**32 for s in plano["sementes"]):
            raise ValueError("Sementes da API devem caber em uint32")
        espaco = plano.get("espaco_parametros")
        if espaco in {"brkga_api_ufes", "brkga_api_ufes_uma_chave"}:
            if espaco == "brkga_api_ufes" and genes != 2:
                raise ValueError("O espaço irace congelado exige dois genes por aula")
            if espaco == "brkga_api_ufes_uma_chave" and genes != 1:
                raise ValueError("O novo espaço irace exige uma chave por aula")
            for cfg in plano["configuracoes"]:
                if cfg["parametros"].get("rcl_tamanho", 3) < 2:
                    raise ValueError("Este espaço exige RCL >= 2")
        if binario:
            from timetable.solver.brkga.compilar_api import conferir_binario

            if plano.get("compilacao_api") != conferir_binario()[1]:
                raise ValueError("Compilação da API diverge do plano congelado")
