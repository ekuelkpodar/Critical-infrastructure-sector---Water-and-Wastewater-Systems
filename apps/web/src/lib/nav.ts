// The Atlas modules, organised into seven navigation groups. `n` is the module number.
export type Module = { n: number; href: string; title: string; purpose: string; icon: string };
export type NavGroup = { key: string; title: string; blurb: string; modules: Module[] };

export const NAV: NavGroup[] = [
  { key: "explore", title: "Explore", blurb: "Start here: the sector at a glance, as a journey of water, on the map and as a network of ideas.", modules: [
    { n: 1, href: "/overview", title: "National Overview", purpose: "Executive water sector dashboard", icon: "LayoutDashboard" },
    { n: 2, href: "/ecosystem", title: "Sector Ecosystem", purpose: "Who does what in the water sector", icon: "Network" },
    { n: 3, href: "/lifecycle", title: "Water Lifecycle", purpose: "Interactive source-to-tap and drain-to-river diagrams", icon: "Recycle" },
    { n: 4, href: "/atlas", title: "Geographic Atlas", purpose: "Aggregated state-level water statistics", icon: "Map" },
    { n: 5, href: "/graph", title: "Knowledge Graph", purpose: "Interactive semantic relationships", icon: "Share2" },
    { n: 6, href: "/cross-sector", title: "Cross-Sector Dependencies", purpose: "Connections to other infrastructure sectors", icon: "Waypoints" },
  ]},
  { key: "industry", title: "Water Systems", blurb: "Drinking water, wastewater and water resources: what each system does and what it is made of.", modules: [
    { n: 7, href: "/drinking-water", title: "Drinking Water", purpose: "Public water systems from source to tap", icon: "GlassWater" },
    { n: 8, href: "/wastewater", title: "Wastewater", purpose: "Collection, treatment and discharge", icon: "Waves" },
    { n: 9, href: "/water-resources", title: "Water Resources", purpose: "Sources, withdrawals and watersheds", icon: "Mountain" },
    { n: 10, href: "/segments/stormwater", title: "Stormwater", purpose: "Runoff, drainage and green infrastructure", icon: "CloudRain" },
    { n: 11, href: "/segments/water-reuse", title: "Water Reuse", purpose: "Recycled water and potable reuse", icon: "RefreshCw" },
    { n: 12, href: "/segments/desalination", title: "Desalination", purpose: "Brackish and seawater treatment", icon: "Droplets" },
    { n: 13, href: "/segments/biosolids-and-resource-recovery", title: "Biosolids and Resource Recovery", purpose: "Solids, energy and nutrient recovery", icon: "Sprout" },
    { n: 14, href: "/segments/decentralized-systems", title: "Decentralized Systems", purpose: "Private wells and onsite wastewater", icon: "Home" },
    { n: 15, href: "/industries", title: "Industry Classification", purpose: "NAICS categories for water, sewage and related industries", icon: "Factory" },
    { n: 16, href: "/substances", title: "Water Quality Encyclopedia", purpose: "Contaminants, treatment chemicals and parameters", icon: "FlaskConical" },
    { n: 17, href: "/facilities", title: "Facility and Asset Taxonomy", purpose: "Educational profiles of generic facility types", icon: "Building2" },
    { n: 18, href: "/organizations", title: "Sector Organizations", purpose: "Agencies, associations, utilities and suppliers", icon: "Landmark" },
  ]},
  { key: "intelligence", title: "Intelligence", blurb: "Statistics, water use, supply chains and infrastructure economics - each number with its source.", modules: [
    { n: 19, href: "/statistics", title: "National Statistics", purpose: "Water systems and population served", icon: "BarChart3" },
    { n: 20, href: "/consumption", title: "Water Consumption", purpose: "Withdrawals and use by category", icon: "Droplet" },
    { n: 21, href: "/economy", title: "Infrastructure Economics", purpose: "Investment needs, prices and employment", icon: "TrendingUp" },
    { n: 22, href: "/environment", title: "Environmental Intelligence", purpose: "Reported discharges to water and treatment works", icon: "Leaf" },
    { n: 23, href: "/supply-chain", title: "Supply Chain Intelligence", purpose: "Category-level value chain relationships", icon: "GitBranch" },
    { n: 24, href: "/raw-materials", title: "Source Waters and Critical Inputs", purpose: "Sources, treatment chemicals, energy and parts", icon: "Layers" },
  ]},
  { key: "security", title: "Security and Safety", blurb: "How utilities protect public health, the environment and operations.", modules: [
    { n: 25, href: "/technology", title: "Operational Technology", purpose: "SCADA, telemetry and automation education", icon: "Cpu" },
    { n: 26, href: "/cyber", title: "Cybersecurity Intelligence", purpose: "Threat categories utilities plan for", icon: "ShieldAlert" },
    { n: 27, href: "/cyber-defense", title: "Cyber Defense Center", purpose: "Defensive controls and implementation guidance", icon: "ShieldCheck" },
    { n: 28, href: "/physical-security", title: "Physical Security", purpose: "Protective security principles", icon: "Lock" },
    { n: 29, href: "/water-safety", title: "Water Safety and Operations", purpose: "Multiple barriers and safe operation", icon: "HardHat" },
    { n: 30, href: "/incidents", title: "Incident Intelligence", purpose: "Lessons from public-record incidents", icon: "History" },
    { n: 31, href: "/regulations", title: "Regulatory Intelligence", purpose: "Laws, standards and guidance with status", icon: "Scale" },
    { n: 32, href: "/emergency", title: "Emergency Preparedness", purpose: "Preparedness and recovery education", icon: "Siren" },
    { n: 33, href: "/resilience", title: "Resilience Intelligence", purpose: "Utility and community resilience", icon: "LifeBuoy" },
  ]},
  { key: "research", title: "Research and Simulation", blurb: "Experiment with fictional systems and follow the research.", modules: [
    { n: 34, href: "/simulation", title: "Simulation Laboratory", purpose: "Synthetic educational simulations", icon: "Activity" },
    { n: 35, href: "/research", title: "Research Intelligence", purpose: "Papers and scientific developments", icon: "BookOpen" },
    { n: 36, href: "/emerging-tech", title: "Emerging Technologies", purpose: "Digital water, advanced treatment and reuse", icon: "Rocket" },
  ]},
  { key: "learn", title: "Learn", blurb: "Courses, quizzes and things to share.", modules: [
    { n: 37, href: "/academy", title: "Learning Academy", purpose: "Interactive educational courses", icon: "GraduationCap" },
    { n: 38, href: "/reports", title: "Reports and Sharing", purpose: "Publish and export educational insights", icon: "FileText" },
  ]},
  { key: "data", title: "Data and Administration", blurb: "Where every number comes from, and how it is reviewed.", modules: [
    { n: 39, href: "/data", title: "Data and Methodology", purpose: "Dataset sources, definitions and limitations", icon: "Database" },
  ]},
];

export const EXTRA_LINKS = [
  { href: "/assistant", title: "Water Intelligence Assistant", purpose: "Ask questions answered from Atlas content", icon: "MessagesSquare" },
  { href: "/assessment", title: "Security Maturity Self-Assessment", purpose: "Private, voluntary organisational self-assessment", icon: "ClipboardCheck" },
];

export const ALL_MODULES: Module[] = NAV.flatMap((g) => g.modules);

export function findModule(pathname: string): { group: NavGroup; module: Module } | null {
  let best: { group: NavGroup; module: Module } | null = null;
  for (const group of NAV) for (const module of group.modules) {
    if (pathname === module.href || pathname.startsWith(module.href + "/")) {
      if (!best || module.href.length > best.module.href.length) best = { group, module };
    }
  }
  return best;
}
