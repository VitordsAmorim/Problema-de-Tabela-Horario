"""Identidade explícita do motor e da compilação nas campanhas temporais."""


def conferir_motor(plano: dict, *, binario: bool = False) -> None:
    motor = plano.get("motor_brkga", "python")
    if motor not in {"python", "api_cpp"}:
        raise ValueError("Motor BRKGA desconhecido")
    genes = plano.get("genes_por_aula", 2)
    if plano.get("metodo") == "brkga":
        if type(genes) is not int or genes not in {1, 2}:
            raise ValueError("BRKGA exige um ou dois genes por aula")
        if plano["problema"] != "ufes" and genes != 2:
            raise ValueError("ITC exige dois genes por aula")
    if motor == "api_cpp":
        if plano["metodo"] != "brkga" or plano["problema"] != "ufes":
            raise ValueError("API C++ exige BRKGA UFES")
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
