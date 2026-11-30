# Supervisor annotations (Paulo Gil) on the 2026-10-14 thesis PDF

PDF page numbers (not printed numbers). Annotations stop at PDF p. 62 of 126. Text in quotes is what the highlight / strike-out covers (extracted automatically, may be partial). Caret = suggested insertion.


## PDF p. 3

- **highlight** on "Dedicated to someone special...": (no text)

## PDF p. 7

- **highlight** on "A few words about the university, financial support, research advisor, dissertation readers, faculty or other professors, lab mates, other f...": (no text)

## PDF p. 9

- **delete**: ""
- **insert**: trajectórias ascensão de foguetes para o espaço
- **comment**: Em minha opinião, cai demasiado nos pormenores das leis. Bastava dizer que pode experimentar leis diferentes, que usou as mais comuns, e dar exemplos, e não entra em pormenores de co-estados e particle swarm optimization

## PDF p. 11

- **delete**: "Ascent guidance laws are usually assessed on the vehicle and mission that motivated them, which"
- **insert**: Rocket ascent trajectory

## PDF p. 28

- **highlight** on "The objective of this thesis is to develop a configurable numerical tool for the simulation and assess- ment of rocket ascent trajectories u...": frase demasiado longa. Parta em 2 ou mais, se necessário
- **delete**: ""
- **insert**: during
- **delete**: ""
- **delete**: ""
- **insert**: simple, fast
- **delete**: ""
- **insert**: trajectory

## PDF p. 29

- **delete**: ""
- **insert**: requires at that altitude
- **comment** on "target orbit requires [6]. During ascent the increment is eroded by gravity, drag, steering and nozzle- pressure losses, and staging extends...": Decidiu não mencionar a equação de Tsiolkovsky aqui, suponho que a introduz noutro lugar, mas talvez merecesse o nome e um (see Eq. (n))
- **delete**: ""
- **insert**: is mainly
- **delete**: "developed in Section 2.4.3 [6]."
- **insert**: that will be shown /  / [não vai deduzir nada conhecido, certo?]
- **highlight** on "An ascent is conventionally divided into powered flight, coasting, and orbital injection, with open-loop guidance inside the atmosphere and ...": O que são open e closed loops? deve definir. Se não está aqui, tirar a ref daqui ou referiri onde está a definição (see p. n)
- **highlight** on "guidance inside the atmosphere and closed-loop guidance above it [6, 9]. Section 2.1 sets out the event sequence, and Section 4.1 the guidan...": Não gosto muito deste estilo uma fase a enviar o leitor para outro lugar. Uma vez aind aOK, mas sistematicamente indicia estrutura deficiente. /  / Em todo o caso, provavelmente é tarde para mudar isso
- **highlight** on "Even once the vehicle, the launch site and the target orbit are fixed, the problem remains underde-": Frase deficiente, soa mal
- **comment**: e constrangimentos como resist~encia de materiais, buckling e forças laterais (lift)?
- **highlight**: answer what? "it" refere-se a quê? Mudou de parágrafo, fica a dúvida qual é o sujeito. /  / É attitude history? Porque fez parágrafo?

## PDF p. 30

- **margin note**: ?
- **highlight**: frase deficiente, não soa bem
- **comment**: A secção Launch Vehicles acabou por ficar fraca, demasiado sucinta e vaga. Suponho que vai voltar ao tema mais tarde. Percebo que seja um cisma decidir o que deve aparacer aqui e mais tarde, mas talvez se pudesse fazer uma divisão melhor. Mas suponho que é tarde para mudar, pois isso tem que ver com estrutura
- **highlight**: Não antes? foi a Apollo que a usou primeiro? O que usara as Geminy e as mercury? E os Russos? /  / Isto porque está dizer que foi adoptada, em vez de utilizada, logo tem que ser a primeira vez que foi usada
- **highlight**: Não pode (i.e. não deve) façlar de GT antes de a definir. Este é um dos problemas de ter reduzido tanto a Sec 1.2, nem os termos introduziu /  / No mínimo tem que dizer o "so-called gravity turn" seguido por uma explicação do que é  /  / Aliás, para o polinomial deve tb explicar o que é numa frase: o polinómio é de que variável?
- **highlight** on "Gravity-turn guidance was originally developed for the lunar Surveyor landing mission and was later used in Mars landing missions such as Vi...": Suspense: promeiro diz onde foi usado etc. e isso é informação complemetar. Mais vale primeiro explicar o que é e depos dizer onde foi usado e se é óptimo ou deixa de ser. /  / Está a deixar a definição de algo para o fim, o que significa que a pessoa não sabe do que fala enquanto discorre sobre o assunto
- **highlight**: Não foi tb no Módulo Lunar?

## PDF p. 31

- **delete**: ""
- **insert**: presented /  / não está a desenvolver nada, quanto muito a implementar
- **delete**: ""
- **insert**: used
- **highlight** on "From the late 1950s and through the 1960s, in [29] and [30] the Pontryagin’s maximum principle and calculus of variations were studied in or...": frase muito longa e esquisita, melhorar
- **highlight** on "As requirements became more complex, optimization remained critical as is demonstrated by the": porque se tornaram mais complexos? Mais exigentes? para ter mais precisão?
- **highlight** on "Space Shuttle’s operational constraints, particularly the need to design a demanding entry trajectory to a horizontal landing which reinforc...": ? trajectórias rde reentrada são outra coisa /  / O problema do SS é a forma, ter asas e uma limitação no ângulo de ataque muito mais limitada que outros foguetes, devido às asas que provocam lift

## PDF p. 32

- **margin note**: ?
- **highlight** on "merical spacecraft trajectory optimization methods including multi-objective and stochastic planning [34], while additional surveys focus on...": Todos estes métodos deviam ser debatidos aqui, não?
- **highlight** on "This thesis is original in both its scope and intent: rather than proposing yet another refinement of a": Isto parece ser escrito por AI, que gosta de engraxar... /  / DEve dizeer o que fez, em particular o que fez de diferente. Deixo o leitor tirar a conclusão de se o scope e intenção são diferentes ou não /  / O tom continua para baixo, a secção deve ser toda reescrita, pois o estilo está infeliz e para mim parece ter sido escrito por AI
- **highlight**: só Terra? / Só com atmosfera?
- **highlight** on "The thesis is organized as follows. Chapter 2 sets out the flight mechanics of the ascent: the forces acting on the vehicle, the atmosphere,...": Fez o que eu disse explicitamente que não devia fazer, no cap n, isto, no cap n+1, aquilo /  / Eu disse para contara  história da tese, tal como desenvolvida no documento, com ênfase para as contribuições originais e sem necessidade de dizer cap ou sec. Para isso vou ao índice /  / Mas há júris que gostam desta inclusão assim

## PDF p. 33

- **comment**: Este capítulo não tem introdução?
- **highlight**: can be /  / [há muito modos de dividir  atrajectória]
- **comment**: yaw maneuver é durannte vertical climb, ainda antes de ultrapassar a torre de controlo

## PDF p. 34

- **highlight** on "Max-q, max-qa: Max-q is the point of maximum dynamic pressure along the trajectory. During this interval, the LV is subjected to its highest...": At this point /  / porqu~e meter tb max-qa? não foi definido, se é outro nome, indique
- **highlight**: não há nenhuma boost phase definida aqui - não considerou boosters até agora (e talvez devesse, mesnmo que o sw não os considere nesta fase)
- **highlight**: ainda não definido /  / as definições devem preceder o uso
- **highlight** on "Second Engine Cutoff (SECO):": Onde está a MECO? /  / esqueceu-se?...

## PDF p. 35

- **comment**: Escreveu g em função da altitude para quê? Vai aproximar g = const.?
- **comment**: A definição é Isp = v_e g0 /  / Isp não é obtido do thrust, determina-o porque /  / T = mdot v_e = mdot g_0 Isp /  / logo dizer que Isp é determinado do thrust está errado /  / Ou melhor, pode defini-lo assim, mas não o pode determinar assim. Ambos Thrust e Isp são determinados do v_e i.e. da termodinâmica do motor, portanto dizer o que disse pode não estar tecnicamente errado, mas é enganador
- **highlight** on "An upper stage operates in near-vacuum, so its thrust and specific impulse are effectively constant over its burn. A first stage does not: i...": pode haver dethrottle, coisa que não mencionou ta,ném antes
- **comment**: Hum, penso que isto tudo tem hipóteses extra
- **highlight** on "The mass flow is set by the vacuum figures, ˙": repare que mdot é precisamnete uma possível variável de controlo, e aqui está a fazer exactamente ao contrário. OK para descobrir o valor, mas não OK para perceber como tudo funciona

## PDF p. 36

- **comment**: Modelos de variação do Isp com altitude não são apresentados aqui? /  / Não os usou nos modelos?
- **comment**: e a depend~encia do alpha?

## PDF p. 37

- **comment**: a que altitudes típicas se pode deitar fora a fairing? /  / porque não está essa info aqui (e outra que comentei antes)?

## PDF p. 39

- **comment**: Não precisava de deduzir equações conhecidas, bastava expliccar o procedimento e depois apresentar as fórmulas finais, bem como relembrar as aproximações. Assim até fica menos legível e chega-se ao fim e já nãos e percebe o que se faz e que aproximações foram feitas. Considere melhoraro texto desta página e eventualmente evitar deduzir equações. xplicasr sim, dizer as saproximações, sim. Deduzir equações, não

## PDF p. 40

- **comment**: Toda esta página está pouco clara e é difícil ler.

## PDF p. 41

- **delete**: ""
- **insert**: is considered / ----------------------------------- / Porquê? /  / azimute não entra? porqu~e?
- **delete**: ""
- **insert**: rotates rigidly with

## PDF p. 42

- **comment**: tem que especificar o plano do movimento, que faz a ligação com a inclinação da órbita e azimute usado /  / Também nunca disse que ia considerar o movimento num plano vertical, i.e. não considerar desvios devido às forças de inércia, e isso é importante (e tem que ver com a secção lá atrás pouco clara /  / E talvez tivesse valoidoa pena escrever primeiro as equações do movimento num plano vertical e depois falar das forças de inércia
- **delete**: ""
- **insert**: the assumptions of Section 2.5.1
- **comment**: Se bem percebo, estas são as equações considerndo a terra esférica mas não diz isso nas assumptions de 2.5.1. E por outro lado essa questão está muito confusa
- **margin note**: ?
- **highlight** on "Every acceleration is resolved along the velocity vector, driving v ˙ through Eq. (2.19a), and normal to it in the trajectory plane, driving...": (no text)

## PDF p. 43

- **arrow/line** (see the Text note beside it)
- **comment**: De onde vem isto? Da secção mal explicada e confusa...? /  / Devia repetir as citações aqui /  / E não tínhamos debatido que não íamos considerar as força de inércia? Mas aqui está a considderar na totalidade. Mas isto muda o plano do movimento
- **highlight** on "The latitude on which the pseudo-accelerations depend is held at its launch-site value for the whole ascent, as the planar formulation impli...": planar formulation é o quê? /  / Vem confusão daqui: há 2 questões, aprocimar a traejctória como sendo num plano vertical e aproximar a terra como sendo plana. Ambas são, em certa medida planar, logo essa expressão é dúbia e já me confundiu. Aliás nem sem se especificopu claramente o que queria dizer com planar. Especifique melhor. Defina a expressão e use uma expressão que não deixe dúvidas, como "vertical plane motion approximation"  /  / As equações (2.20-2.21) são só para avaliar e não foram incluídas no movimento? Isso não é nada claro, o que leva a grande confusão de interpretação

## PDF p. 44

- **delete**: ""
- **insert**: The four typical main losses
- **highlight** on "The losses are integrals along the path flown, so the identity cannot be evaluated before a trajectory exists: it diagnoses a trajectory a p...": reveja a frase, tem um : no meio da frase um bocado estranho e com 4 equações a seguir oprecisava de um : antes. Por outro lado na frase anterior usou um : para uma equação, talvez sem necessidade...
- **highlight**: o residuo de quê, e não distribuído onde? Isto não está nada claro
- **highlight**: pode ser uma perda, se a órbita for quase polar ou retrógrada

## PDF p. 45

- **highlight**: ? nãos e percebe a frase /  / tem que especificar os termos da equação (2.26) /  / Suponho que isto vem lá de trás, logo está a repetir-se, e continua a não explicar bem
- **comment**: Cap precisa de uma coda, uma espécie de conclusão. O que vimos neste capítulo, e como vamos usar essa informação. Não precisa ser long, mas tal como falta uma Introdução ao capítulo, tb falta uma conclusão

## PDF p. 46

- **highlight**: frase precisa ser revista
- **highlight** on "≈ 0 . 0": se são parâmetros que dá, deve ser exactamente zero, não aproxmadamente zero
- **highlight**: Isto está a frente, no cap seguinte, e lá não tem nada, passou para apêndice? /  / Evite estar referencia e explique, como um exemplo /  / Deve evitar citar para a frente. E 4.2 ficou esvaziado, pense em mudar

## PDF p. 49

- **highlight** on "a swarm, and its principal appeal lies in the simplicity of the resulting formulation. It is the heuristic adopted in this work, and the alg...": Porquê? /  / Ser simples não chega, tem que argumentar mais, por exemplo ser simples sem prejudicar o resultado e ancorar isso na literatura, que deve mostrar que é competitivo
- **highlight** on "Despite the volume of literature devoted to the technique, most of it has concentrated on topological and multimodal mathematical problems [...": ? duvido PSO tem sido usado em tudo e mais umas botas e o artigo que cita tem mais de 20 anos
- **highlight**: Para quê? Acho que explicou, mas entretanto incluiu uma bib review de métodos de optimização que se torna importante relembrar o leitor de porque está a fazer istotudo. Suponho que é uma trajectória óptima, ams quais são as premissas? Continua a ter uma parte vertical no início? Quais sãso osparãmetros? Nad disso se percebe aqui e nas páginas seguintes. Está a debitar imensa informaçãod e pormenores e não explicou o panorama geral; o que pretende com tudo isto

## PDF p. 51

- **highlight** on "Here, subscripts denote partial derivatives with respect to the corresponding variables and are taken": (no text)

## PDF p. 52

- **comment**: para cada instante de tempo, certo?
- **comment**: Lembrei-me agora: se esta optimização é feita deste o proncípio, há uma restrição para o coast. Ele não pode começar antes de uma certa alttitude, devido à atmosfera. Como é, pensou nisso? Ou ele está restrito ao último estágio? Se sim, o que está a optimizar dos outros estágios?

## PDF p. 53

- **highlight**: não confundir com stages?
- **delete**: ""
- **insert**: 
- **highlight** on "The population-based paths use the tight setting because their objective scores the terminal radius": incompreensível
- **highlight** on "the radius is indistinguishable from a mis-targeted trajectory, and the swarm converges on the numerical artifact. Their maximum step is rel...": incompreensível
- **highlight**: não falou de brute-force path até agora, logo não sei do que fala.. E parece estar a usar sistematicamente path  para trajectory, que me parece mais correcto
- **delete**: ""
- **insert**: described in
- **delete**: ""
- **insert**: 
- **highlight** on "Brute force, powered arcs": (no text)
- **highlight** on "Brute force, coast to apogee": (no text)
- **highlight** on "Coast / direct / indirect / segmented": (no text)
- **highlight**: trajectory?
- **comment** on "Brute force, coast to apogee Coast / direct / indirect / segmented": Não foram definidos

## PDF p. 54

- **comment**: como foram os valores escolhidos?
- **highlight** on "Choosing the kick angle, the coast and burn timing, or the costate initial values that yield the best": Não se começa uma secção assim, está a falar de quÊ? Faça uma introdução ao que vai falar
- **highlight**: escolher o quê do coast?
- **highlight**: qual deles?
- **highlight** on "The outer optimizer is guidance-agnostic throughout, and deliberately so: it supplies a design vec-": Há um inner e um outer optimizers? Nunca disse. E cada um faz o quÊ? nunca disse /  / Tem de dizer isso no início, antes de falar de pormenores. Floresta antes de árvores, introduções aos assuntos
- **comment**: Até agora não vi em nenhum local a descrição do problema geral que está a construir: tem diversas guidance laws, tem um algoritmos de optimização. Como funciona isso tudo? Isso deve ser explicado entes destes pormenores todos de optimização e parãmetros
- **highlight**: como estão below (in Section n, não use below) nãos ei do que fala e qual é o problema
- **highlight**: de quê onde?

## PDF p. 55

- **highlight**: Está farto de falar no Brute-force e só agora o vai explicar?

## PDF p. 56

- **margin note**: usando que método? há optimização aqui?
- **margin note**: como calcula o delta-v? é instantaneo ou calcula uma powered trajectory?
- **margin note**: Então no fim só há um delta v para acertar a trajectória, o coast é sempre até atingir a altitude desejada? Isso é uma limitação que não referiu
- **highlight**: ?
- **comment** on "advances the powered trajectory to the cut-off event and it is the only part occupied by the guidance law,": Confuso. O que está a dizer é que antes do último estágio só é usado um algorimo, e que a única variável a optimizar é o kick angle. E não falou nada desse algoritmo. É um gravity-turn? Não o descreveu /  / Nunca deu uma panorâmica geral do problema, só descreve pormenores

## PDF p. 57

- **comment** on "and the event fires just before the cut-off. The cut-off is then placed by a root search at the instant": palavras palavras palavras umas atrás das outras, é muito difícil seguir o que está a dizer. Não fez uma introdução a dar a big picture, o que torna tudo isto incomprensível. Passa de um pormenor para o seguinte sem explicação nem ligação
- **highlight** on "For higher-dimensional design spaces the particle swarm of Section 3.2.3 is employed: each particle": Novamente, porque estou a ler isto aqui. Começou a falr de trajectórias e agora volta ao PSO, porquê? E vai agora optimizar o qu~e? E qual a relação disto com o que acabou de dizer, também de modo confuso? /  / A escrita deste capítulo está uma confusão

## PDF p. 58

- **highlight** on "This architecture searches a four-variable design vector with particle swarm optimization [71],": está a referir-se a quê? Ao coast? como define o coast num referencial não inercial?
- **comment**: Está, aparentemente, a falar da trajectória novamente. não há nenhuma ligação apresnetada entre isto e o que falou antes

## PDF p. 59

- **highlight** on "This architecture inserts the payload with a single continuous Stage-2 burn of chosen length, with no": Até agora não falou de arquitectura, (de quê?) nem disse que havia várias, logo o leitor não sabe do que fala- Tem antes dos pormenores deste capítulo, definir o que são as arquitecturas, como funcionam e como sãoe scolhidas, dar a visão geral antes destes pormonores todos que, ainda assim, precisam de ligação e contexto, em vez de serem despejados uns atrás dos outros
- **highlight** on "This architecture realizes the optimal-control reference trajectory formulated in Section 3.2.5. The": (no text)

## PDF p. 60

- **highlight** on "The local refinement of Section 3.2.4 solves the necessary conditions from the swarm’s best particle,": Há um refinement? para qu~e? porquê?"The local..." significa que está a falar de algo que o leitor já deve reconhecer, mas não me lembro do que é. Refinement de quê? Se passaram muitas páginas, relembre o leitor

## PDF p. 61

- **highlight** on "The same refinement is applied to the gravity turn flown under the coast-parameter architecture. A guidance law carries no costates, so at f...": Não é lugar para falar disto, na visão geral inicial é que deve explicar porque alguns troços ou control laws precisam de refinement. Aqui entra por um ouvido e sai por outro
- **highlight** on "The architectures above fly a single guidance law for the whole guided ascent. An optional seg-": Consegue vero suspense? falou de pormenores até agora, introduziu termos antes de os definir, uma salgalhada e agora é que introduz as arquitecturas? já perdeu o leitor /  / As above? Não use above, falámos sobre isto, In Sections k.n,  /  / E estas têm uma característica, ma são todas as que vai definir? Tudo isso tem que vir no início, anets dos pormenores
- **highlight** on "lectable laws rather than a forced prefix. Every non-final segment steers toward the optimal ( h,v,γ ) waypoint read from a cached indirect ...": Se bem estou a perceber, isto não faz sentido. Tem um óptico calculado? Então para quê usar estes?
- **highlight**: "the" reference GT? o que é isso?

## PDF p. 62

- **highlight**: o que estamos a ver? isto é pouco ionformativo. As cores são o quê?
- **highlight** on "A hand-off changes the steering objective, not the vehicle, so it need not coincide with staging:": ?
