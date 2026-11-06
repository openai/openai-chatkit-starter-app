export type IdeaTerritory = {
  id: string;
  number: string;
  title: string;
  signal: string;
  instruction: string;
};

export type IdeaSource = {
  title: string;
  url: string;
};

export type DiscoveredIdea = {
  number: string;
  territory: string;
  title: string;
  signal: string;
  prompt: string;
  sources: IdeaSource[];
};

export const IDEA_TERRITORIES: IdeaTerritory[] = [
  {
    id: "tutorial",
    number: "01",
    title: "Manos al código",
    signal: "Construye paso a paso algo útil con IA",
    instruction:
      "Propón un tutorial práctico para integrar inteligencia artificial en un proyecto real: APIs de modelos, agentes, RAG, MCP, chatbots o automatizaciones con IA, usando si encaja WordPress, Astro o Next.js. Parte de una necesidad concreta de un profesional o pequeño negocio. Define qué se construirá, los requisitos, el coste aproximado de uso y cómo comprobar que funciona. Prioriza ejemplos aplicables al trabajo de ElSaltoWeb y documentación oficial.",
  },
  {
    id: "opinion",
    number: "02",
    title: "Criterio propio",
    signal: "Pon una decisión sobre IA encima de la mesa",
    instruction:
      "Encuentra una decisión sobre IA que genere dudas al desarrollar webs y herramientas para clientes: modelo propietario o abierto, API o ejecución local, agente o flujo determinista, RAG o ajuste fino, IA o proceso convencional. Plantea una opinión argumentada considerando presupuesto, privacidad, mantenimiento, autonomía del cliente y complejidad. Evita posiciones absolutas y no atribuyas al autor experiencias que no estén documentadas.",
  },
  {
    id: "trend",
    number: "03",
    title: "Del cambio al uso",
    signal: "Explica qué novedad de IA merece la pena aplicar",
    instruction:
      "Busca una novedad verificable en inteligencia artificial: un modelo, una función, un cambio de precios, una regulación o un estándar. Explica qué problema puede resolver para un freelance, una agencia pequeña o una pyme, qué limitaciones tiene y cuándo merece la pena probarla. Prioriza cambios con aplicaciones concretas sobre anuncios llamativos.",
  },
  {
    id: "case-study",
    number: "04",
    title: "Desde mi GitHub",
    signal: "Explora cómo está construido un proyecto con IA",
    instruction:
      "Selecciona un repositorio público de https://github.com/AndrewUru que use inteligencia artificial o que pueda ampliarse con ella, y propón un caso de estudio basado en su código, README y estructura. Explica qué permite hacer el proyecto, qué tecnologías utiliza y qué aprendizajes prácticos pueden extraerse de su implementación. Centra el artículo en una funcionalidad, integración o decisión técnica concreta relacionada con la IA e incluye enlaces al repositorio y a los archivos relevantes. Distingue las funcionalidades implementadas de las propuestas o pendientes. Si deriva de una plantilla o proyecto externo, reconoce su origen y no atribuyas todo el desarrollo al autor. No inventes motivaciones, métricas, resultados ni usos en producción. Si no puedes acceder al contenido del repositorio, indícalo y solicita el material necesario.",
  },
  {
    id: "discovery",
    number: "05",
    title: "En el radar",
    signal: "Encuentra una herramienta de IA con una utilidad clara",
    instruction:
      "Descubre una herramienta de IA, modelo abierto, repositorio de código abierto, API o servidor MCP útil para crear webs, gestionar contenido o automatizar tareas de pequeños negocios. Explica qué permite hacer, en qué proyecto encajaría y qué habría que comprobar antes de adoptarlo: licencia, costes, privacidad de los datos, mantenimiento y dependencia del proveedor. Evita listas genéricas de herramientas.",
  },
  {
    id: "experiment",
    number: "06",
    title: "Laboratorio IA",
    signal: "Prueba un modelo o agente y comprueba sus límites",
    instruction:
      "Propón un experimento acotado con IA relacionado con los intereses del autor: chatbots embebibles, agentes, asistentes de voz, generación de imágenes, comparativas de modelos o automatizaciones. Define una pregunta, un prototipo mínimo y criterios observables para evaluar el resultado, como calidad, coste o latencia. Preséntalo como una prueba pendiente, sin dar por hecho que funcionará ni atribuir resultados al autor.",
  },
];

// Temas de IA ligados a los proyectos y ámbitos de trabajo de ElSaltoWeb.
// Cada selección aporta un contexto concreto al generador de ideas.
export const IDEA_BEATS = [
  "chatbots con IA embebidos en WordPress y otras páginas web",
  "RAG y asistentes que responden a partir de documentos de un negocio",
  "interfaces de voz y asistentes conversacionales para sitios web",
  "agentes de IA: herramientas, memoria, límites y supervisión",
  "MCP y conexión de modelos con datos y servicios externos",
  "agentes de programación y revisión de código en el trabajo freelance",
  "automatización con IA mediante APIs, webhooks y herramientas no-code",
  "IA en WordPress y Elementor: plugins, generación de contenido y mantenimiento",
  "IA en WooCommerce: catálogos, descripciones, búsqueda y atención al cliente",
  "funciones de IA en aplicaciones Next.js: streaming, SDK y salidas estructuradas",
  "búsqueda semántica y embeddings con Supabase y PostgreSQL",
  "modelos abiertos y ejecución local frente a APIs comerciales",
  "elegir modelo: calidad, latencia y coste por tarea",
  "control de costes de IA: tokens, caché y límites de uso",
  "evaluación de respuestas: pruebas, alucinaciones y calidad en producción",
  "seguridad en aplicaciones con IA: inyección de prompts y permisos",
  "privacidad, RGPD y datos de clientes al usar servicios de IA",
  "Reglamento Europeo de IA: qué implica para pymes y desarrolladores",
  "generación de imágenes y vídeo con IA para webs y redes sociales",
  "flujos editoriales con IA: investigación, redacción y revisión humana",
  "SEO y visibilidad de una web en buscadores y respuestas generadas por IA",
  "diseño de interfaces para productos con IA: errores, espera y confianza",
  "IA en la gestión de pymes: inventario, documentos y atención al cliente",
  "presupuestar proyectos con IA para clientes: alcance, costes y mantenimiento",
  "de prototipo con IA a producto: validación, costes y decisiones técnicas",
  "aprender IA de forma autodidacta mediante proyectos pequeños",
] as const;

export function pickIdeaBeat(): string {
  return IDEA_BEATS[Math.floor(Math.random() * IDEA_BEATS.length)];
}

export function findIdeaTerritory(
  id: string
): IdeaTerritory | undefined {
  return IDEA_TERRITORIES.find((territory) => territory.id === id);
}