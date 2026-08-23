import asyncio

from sqlalchemy import update

from app.core.database import async_session_factory
from app.models.exercise import ExerciseModel

# Mapeamento de 85 Exercícios -> Descrições técnicas em PT-BR
DESCRIPTIONS = {
    "Supina Reta com Barra": "Deite no banco plano, segure a barra com pegada um pouco mais larga que os ombros. Desça a barra até o meio do peito de forma controlada e empurre-a de volta ao topo.",
    "Supina Reta com Halteres": "Deite no banco plano com um halter em cada mão. Inicie com os halteres acima do peito e desça-os lateralmente até sentir o peito alongar, então empurre para cima.",
    "Supina Inclinada com Barra": "Deite no banco inclinado (30-45°). Desça a barra até a parte superior do peito e empurre para cima, focando na região clavicular do peitoral.",
    "Supina Inclinada com Halteres": "Deite no banco inclinado com halteres. Desça os halteres em direção aos ombros e empurre-os para cima, mantendo o controle do movimento.",
    "Supina Declinada com Barra": "Deite no banco declinado. Desça a barra até a parte inferior do peito e empurre-a para cima, focando na parte inferior do peitoral.",
    "Crucifixo com Halteres": "Deite no banco e segure os halteres acima do peito. Abra os braços lateralmente com os cotovelos levemente flexionados até sentir o peito alongar e feche-os de volta.",
    "Crossover": "Em pé entre as polias, puxe os cabos em direção à frente do corpo, cruzando as mãos levemente no final para contrair o peitoral.",
    "Peck Deck (Voador)": "Sentado na máquina, apoie os braços e feche-os em frente ao corpo, focando na contração máxima do músculo do peito.",
    "Flexão de Braço": "Posição de prancha com as mãos no chão. Desça o corpo mantendo o tronco reto até quase tocar o chão e empurre de volta.",
    "Chest Press Máquina": "Sentado na máquina de supino, empurre as alças para frente e retorne lentamente, mantendo os ombros encaixados.",
    "Puxada Frontal": "Sentado na máquina de lat pulldown, puxe a barra em direção à parte superior do peito, focando em descer as escápulas.",
    "Puxada Frontal Fechada": "Use o triângulo na polia alta e puxe em direção ao peito, mantendo os cotovelos próximos ao corpo.",
    "Puxada Supinada": "Puxe a barra com as palmas voltadas para você (pegada supinada), focando no trabalho das costas e bíceps.",
    "Remada Curvada com Barra": "Incline o tronco para frente, mantenha a coluna reta e puxe a barra em direção ao abdômen, apertando as costas.",
    "Remada Curvada Supinada": "Similar à remada curvada, mas com as palmas das mãos voltadas para cima, enfatizando a parte inferior das costas e bíceps.",
    "Remada Unilateral com Halter": "Apoie uma mão no banco e puxe o halter com a outra em direção à cintura, mantendo o cotovelo rente ao corpo.",
    "Remada Cavalinho": "Com a barra entre as pernas, use o suporte e puxe o peso em direção ao peito/abdômen, mantendo o tronco inclinado.",
    "Remada Baixa (Triângulo)": "Sentado na máquina de remada, puxe o triângulo em direção ao umbigo, focando na contração das escápulas.",
    "Remada Sentada (Polia)": "Sentado com os pés apoiados, puxe a barra ou triângulo em direção ao tronco, mantendo a postura ereta.",
    "Pullover com Halter": "Deitado no banco, segure um halter com as duas mãos acima do peito. Leve-o para trás da cabeça até sentir as costas alongarem e retorne.",
    "Agachamento Livre": "Barra sobre o trapézio, desça o quadril como se fosse sentar em uma cadeira, mantendo a coluna neutra e os pés firmes.",
    "Agachamento Frontal": "Segure a barra à frente dos ombros (deltoide anterior). Agache mantendo o tronco bem vertical.",
    "Leg Press 45°": "Empurre a plataforma com os pés, mantendo o quadril bem apoiado. Não estenda totalmente os joelhos no topo.",
    "Cadeira Extensora": "Sentado na máquina, estenda as pernas para cima focando na contração do quadríceps.",
    "Mesa Flexora": "Deitado de barriga para baixo, flexione os joelhos trazendo o rolo em direção aos glúteos para trabalhar os posteriores de coxa.",
    "Cadeira Flexora": "Sentado, empurre o rolo para baixo/trás, flexionando os joelhos para trabalhar os posteriores de coxa.",
    "Stiff": "Com a barra ou halteres, desça o tronco para frente com as pernas quase esticadas, sentindo o alongamento dos posteriores e glúteos.",
    "RDL (Romanian Deadlift)": "Hinge de quadril mantendo a barra rente às pernas e descendo até logo abaixo dos joelhos, focando em empurrar o quadril para trás.",
    "Afundo / Passada": "Dê um passo à frente e desça o joelho de trás em direção ao chão, mantendo o tronco equilibrado.",
    "Bulgarian Split Squat": "Um pé apoiado atrás em um banco. Desça o joelho de trás em direção ao chão, focando na perna da frente.",
    "Panturrilha em Pé": "Na máquina ou step, fique na ponta dos pés e desça o máximo possível para alongar a panturrilha.",
    "Panturrilha Sentado": "Sentado na máquina, eleve os calcanhares contra a resistência para isolar o músculo sóleo.",
    "Hack Squat": "Máquina de agachamento inclinado. Desça controladamente e empurre, protegendo a coluna no apoio da máquina.",
    "Sissy Squat": "Incline o corpo para trás enquanto flexiona os joelhos, mantendo o quadril estendido. Excelente para isolar o quadríceps.",
    "Desenvolvimento Militar": "Em pé, empurre a barra acima da cabeça até a extensão total dos braços, mantendo o abdômen contraído.",
    "Desenvolvimento com Halteres": "Sentado ou em pé, empurre os halteres para cima partindo da altura das orelhas.",
    "Elevação Lateral": "Eleve os braços lateralmente até a altura dos ombros, mantendo uma leve flexão nos cotovelos.",
    "Elevação Frontal": "Eleve os braços à frente do corpo até a altura dos ombros, alternando ou simultaneamente.",
    "Crucifixo Inverso": "Inclinado para frente ou na máquina, abra os braços para trás para trabalhar o deltoide posterior.",
    "Arnold Press": "Inicie com os halteres à frente do rosto e gire as palmas para fora enquanto empurra para cima.",
    "Remada Alta": "Puxe a barra ou halteres em direção ao queixo, mantendo os cotovelos acima da linha da mão.",
    "Face Pull": "Na polia alta com corda, puxe em direção ao rosto abrindo os cotovelos lateralmente, focando nos ombros posteriores e trapézio.",
    "Desenvolvimento Máquina": "Sentado na máquina de ombros, empurre as alças para cima de forma controlada.",
    "Landmine Press": "Com uma ponta da barra no chão ou suporte, empurre a outra ponta para frente e para cima com uma mão.",
    "Rosca Direta": "Em pé, flexione os braços trazendo a barra em direção aos ombros sem balançar o corpo.",
    "Rosca Alternada": "Segure halteres e flexione um braço de cada vez, girando o punho para cima durante o movimento.",
    "Rosca Martelo": "Flexione os braços segurando os halteres com pegada neutra (palmas voltadas uma para a outra).",
    "Rosca Scott": "Apoie os braços no banco Scott e flexione, isolando totalmente o bíceps e evitando o uso do ombro.",
    "Rosca Concentrada": "Sentado, apoie o cotovelo na parte interna da coxa e flexione o halter em direção ao ombro.",
    "Rosca Inclinada": "Sentado no banco inclinado a 45°, flexione os halteres. O alongamento inicial aumenta o recrutamento do bíceps.",
    "Rosca na Polia": "Na polia baixa, flexione a barra em direção aos ombros mantendo a tensão constante do cabo.",
    "Spider Curl": "Inclinado sobre o banco, deixe os braços pendurados para frente e flexione a barra, eliminando qualquer impulso.",
    "Rosca Zottman": "Suba na rosca direta padrão e gire o punho no topo, descendo com as palmas voltadas para baixo.",
    "Barra Fixa Supinada": "Puxe o corpo para cima na barra com as palmas voltadas para você, enfatizando bíceps e costas.",
    "Tríceps Pulley": "Na polia alta, empurre a barra para baixo até estender totalmente os braços, mantendo os cotovelos fixos.",
    "Tríceps Corda": "Na polia alta, empurre a corda para baixo abrindo as mãos no final do movimento para contração máxima.",
    "Tríceps Testa": "Deitado, desça a barra EZ em direção à testa e estenda os braços verticalmente.",
    "Tríceps Francês": "Segure o halter com as duas mãos por trás da cabeça e estenda os braços para cima.",
    "Supina Fechada": "Supino reto com as mãos próximas (largura dos ombros), focando o esforço no tríceps.",
    "Mergulho / Paralelas": "Suspenda o corpo nas barras paralelas e desça flexionando os cotovelos, empurrando de volta ao topo.",
    "Tríceps Coice": "Inclinado para frente, estenda o braço para trás mantendo o cotovelo fixo e paralelo ao tronco.",
    "Flexão Diamante": "Flexão de braço com as mãos próximas em formato de diamante, focando no tríceps.",
    "Tríceps Banco": "Apoie as mãos em um banco atrás de você e desça o corpo, empurrando de volta com a força do tríceps.",
    "JM Press": "Híbrido entre supino e tríceps testa, descendo a barra em direção ao pescoço/queixo e estendendo.",
    "Prancha Frontal": "Apoie os antebraços e pontas dos pés no chão, mantendo o corpo reto e o core contraído.",
    "Prancha Lateral": "Apoie-se de lado em um antebraço e lateral do pé, mantendo o quadril elevado e alinhado.",
    "Abdominal Crunch": "Deitado com joelhos flexionados, eleve apenas os ombros do chão contraindo o abdômen.",
    "Abdominal Bicicleta": "Deitado, leve o cotovelo em direção ao joelho oposto alternadamente, simulando pedalar.",
    "Elevação de Pernas": "Deitado ou pendurado, eleve as pernas esticadas até 90 graus para trabalhar o abdômen inferior.",
    "Abdominal na Polia": "Ajoelhado de costas para a polia alta, puxe a corda em direção ao chão contraindo o abdômen.",
    "Russian Twist": "Sentado com os pés elevados, rotacione o tronco de um lado para o outro, podendo usar peso.",
    "Dead Bug": "Deitado, mova braço e perna opostos em direção ao chão simultaneamente mantendo a lombar no solo.",
    "Bird Dog": "Em quatro apoios, estenda braço e perna opostos mantendo o equilíbrio e a coluna alinhada.",
    "Pallof Press": "Segure o cabo lateralmente e empurre à frente do peito, resistindo à força que tenta girar seu tronco.",
    "Corrida": "Atividade cardiovascular de impacto, ideal para queima calórica e resistência aeróbica.",
    "Ciclismo": "Pedalagem em bike estacionária ou de rua, focando em resistência cardiovascular e membros inferiores.",
    "Remo Indoor": "Simulação de remo, trabalhando simultaneamente pernas, costas e condicionamento cardiovascular.",
    "Elíptico": "Movimento fluido de baixo impacto que trabalha membros superiores e inferiores simultaneamente.",
    "Pular Corda": "Exercício de alta intensidade para coordenação, agilidade e condicionamento cardiovascular.",
    "HIIT": "Treinamento intervalado de alta intensidade, alternando períodos de esforço máximo com descanso.",
    "Alongamento Dinâmico": "Movimentos controlados que preparam as articulações e músculos para o treino, aumentando a amplitude.",
    "Cat-Cow": "Movimento de ioga para mobilidade da coluna, alternando entre arquear e arredondar as costas.",
    "Rotação Torácica": "Exercício de mobilidade para a coluna média, essencial para saúde dos ombros e postura.",
    "Fluxo de Mobilidade de Quadril": "Sequência de movimentos para abrir e soltar as articulações do quadril.",
    "World's Greatest Stretch": "Complexo de alongamento que trabalha quase todas as cadeias musculares em um só fluxo dinâmico.",
    # ── Adicionados junto com a importação da free-exercise-db ──
    "Levantamento Terra": "Com a barra rente às canelas, desça o quadril, mantenha a coluna neutra e levante empurrando o chão com os pés até estender quadril e joelhos.",
    "Barra Fixa Pronada": "Pendurado na barra com pegada pronada além da largura dos ombros, puxe o corpo até o queixo passar a barra, descendo controlado.",
    "Encolhimento com Barra": "Em pé segurando a barra, eleve os ombros em direção às orelhas sem flexionar os cotovelos, e desça devagar.",
    "Encolhimento com Halteres": "Mesmo movimento do encolhimento com barra, com um halter em cada mão ao lado do corpo, permitindo amplitude maior.",
    "Hiperextensão Lombar": "No banco romano, desça o tronco flexionando o quadril e suba até alinhar tronco e pernas, sem hiperestender a lombar.",
    "Power Clean": "Puxada explosiva do chão até a altura dos ombros, recebendo a barra na posição de rack. Movimento técnico — priorize a execução antes da carga.",
    "Levantamento Terra Sumô": "Pés bem afastados e mãos por dentro dos joelhos. Desça o quadril, mantenha o peito aberto e estenda quadril e joelhos juntos.",
    "Elevação Pélvica (Hip Thrust)": "Costas apoiadas no banco e barra sobre o quadril. Eleve o quadril até alinhar tronco e coxas, contraindo os glúteos no topo.",
    "Ponte de Glúteo": "Deitado de costas com joelhos flexionados, eleve o quadril até alinhar tronco e coxas, mantendo a contração no topo.",
    "Agachamento Sumô": "Pés bem afastados e pontas voltadas para fora. Desça o quadril entre os calcanhares, enfatizando adutores e glúteos.",
    "Cadeira Abdutora": "Sentado na máquina, afaste os joelhos contra a resistência e retorne devagar, trabalhando o glúteo médio.",
    "Cadeira Adutora": "Sentado na máquina, aproxime os joelhos contra a resistência e volte controlando o alongamento dos adutores.",
    "Good Morning": "Barra no trapézio, joelhos levemente flexionados. Incline o tronco à frente empurrando o quadril para trás e volte contraindo os glúteos.",
    "Step Up": "Suba em um banco ou caixa com uma perna, estendendo o quadril no topo, e desça controlando o movimento.",
    "Supina Declinada com Halteres": "Deitado no banco declinado com halteres, desça na linha do peito inferior e empurre para cima sem travar os cotovelos.",
    "Rosca Inversa": "Segure a barra com pegada pronada e flexione os cotovelos, enfatizando o braquiorradial e os antebraços.",
    "Mountain Climber": "Em posição de prancha alta, traga os joelhos ao peito alternadamente em ritmo acelerado, mantendo o quadril estável.",
    "Roda Abdominal": "Ajoelhado segurando a roda, role para frente mantendo o abdômen contraído e a lombar neutra, e retorne à posição inicial.",
    "Elevação de Pernas na Barra": "Pendurado na barra, eleve as pernas até a altura do quadril ou acima, evitando balanço do corpo.",
    "Escada (Stairmaster)": "Simulador de escada em ritmo contínuo. Mantenha o tronco ereto e evite apoiar o peso nos braços.",
    "Caminhada na Esteira": "Caminhada em ritmo moderado, com ou sem inclinação. Boa opção de cardio de baixo impacto e recuperação ativa.",
    "Farmer's Walk": "Caminhe segurando peso pesado em cada mão, ombros encaixados e tronco ereto. Trabalha pegada, core e postura.",
}


async def seed_descriptions() -> int:
    async with async_session_factory() as session:
        updated = 0
        for name, desc in DESCRIPTIONS.items():
            print(f"Atualizando descrição para: {name}")
            stmt = update(ExerciseModel).where(ExerciseModel.name == name).values(description=desc)
            await session.execute(stmt)
            updated += 1
        await session.commit()
        print(f"Tudo pronto! {updated} descrições atualizadas.")
        return updated


if __name__ == "__main__":
    asyncio.run(seed_descriptions())
