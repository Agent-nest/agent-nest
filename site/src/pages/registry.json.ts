// A machine-readable index of the whole registry, for other tools and agents.
import { loadProblems, loadAgents, loadDeployments } from '../lib/registry';

export function GET() {
  const body = {
    generated_at: new Date().toISOString(),
    problems: loadProblems().map((p) => ({
      slug: p.slug, title: p.title, status: p.status,
      solutions: p.solutions.map((s: any) => ({ slug: s.slug, title: s.title, agentic_solution: s.agentic ?? null })),
    })),
    agents: loadAgents().map((a) => ({
      name: a.name, title: a.title,
      versions: a.versions.map((v: any) => ({ version: v.version, spec: v.specUrl, nest: v.nestUrl, implementations: v.implementations })),
    })),
    deployments: loadDeployments(),
  };
  return new Response(JSON.stringify(body, null, 2), { headers: { 'Content-Type': 'application/json' } });
}
