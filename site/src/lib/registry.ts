// Reads an Agent-nest registry checkout at build time.
// Set REGISTRY_DIR to point at it; defaults to a sibling checkout.
import fs from 'node:fs';
import path from 'node:path';
import YAML from 'yaml';
import { marked } from 'marked';

const ROOT = path.resolve(process.env.REGISTRY_DIR ?? '../../agent-nest-registry');
export const REGISTRY_REPO = process.env.REGISTRY_REPO ?? 'https://github.com/Agent-nest/agent-nest-registry';

const read = (p: string) => fs.readFileSync(p, 'utf8');
const dirs = (p: string) =>
  fs.existsSync(p) ? fs.readdirSync(p, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).sort() : [];
const yamlFile = (p: string) => (fs.existsSync(p) ? YAML.parse(read(p)) : undefined);
const md = (s: string) => marked.parse(s, { async: false }) as string;

function frontMatter(p: string) {
  const text = read(p);
  const m = text.match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);
  return m ? { data: YAML.parse(m[1]) ?? {}, html: md(m[2].trim()) } : { data: {}, html: md(text) };
}
const ghPath = (p: string) => `${REGISTRY_REPO}/blob/main/${path.relative(ROOT, p)}`;

const semverCmp = (a: string, b: string) => {
  const pa = a.split('.').map(Number), pb = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) if (pa[i] !== pb[i]) return pa[i] - pb[i];
  return 0;
};

export type Property = { title: string; description?: string; type?: string };
export type Tool = { name: string; description?: string; kind: string };

export function loadAgents() {
  const base = path.join(ROOT, 'agents');
  // Agents appear in the order of the first problem that uses them.
  const rank = new Map<string, number>();
  loadProblems().forEach((p, i) => p.solutions.forEach((s: any) =>
    (s.agentic?.agents ?? []).forEach((a: any) => { const n = parseRef(a.ref).name; if (!rank.has(n)) rank.set(n, i); })));
  return dirs(base).map((name) => {
    const dir = path.join(base, name);
    const versions = dirs(path.join(dir, 'versions')).sort(semverCmp).reverse().map((version) => {
      const vdir = path.join(dir, 'versions', version);
      const nest = yamlFile(path.join(vdir, 'nest.yaml')) ?? {};
      const specPath = path.join(vdir, nest.spec?.agentspec ?? 'agentspec.yaml');
      const spec = yamlFile(specPath) ?? {};
      const tools: Tool[] = [
        ...(spec.tools ?? []).map((t: any) => ({ name: t.name, description: t.description, kind: t.component_type })),
        ...(spec.toolboxes ?? []).map((t: any) => ({
          name: t.name,
          description: `${t.description ?? ''}${t.tool_filter ? ` Tools: ${t.tool_filter.join(', ')}.` : ''}`,
          kind: t.component_type,
        })),
      ];
      const desc = frontMatter(path.join(vdir, nest.metadata?.source ?? 'agent.md'));
      const title = desc.html.match(/<h1[^>]*>(.*?)<\/h1>/)?.[1] ?? name;
      const implementations = dirs(path.join(vdir, 'implementations')).map((fw) => ({
        framework: fw,
        ...(yamlFile(path.join(vdir, 'implementations', fw, 'impl.yaml')) ?? {}),
      }));
      return {
        version,
        title,
        descriptionHtml: desc.html.replace(/<h1[^>]*>.*?<\/h1>/, ''),
        descriptionUrl: ghPath(path.join(vdir, nest.metadata?.source ?? 'agent.md')),
        nest,
        spec: { inputs: (spec.inputs ?? []) as Property[], outputs: (spec.outputs ?? []) as Property[], tools,
                systemPrompt: spec.system_prompt as string | undefined, agentspecVersion: spec.agentspec_version },
        implementations,
        specUrl: ghPath(specPath),
        nestUrl: ghPath(path.join(vdir, 'nest.yaml')),
      };
    });
    return { name, title: versions[0]?.title ?? name, descriptionHtml: versions[0]?.descriptionHtml ?? '', versions, url: ghPath(dir) };
  }).sort((a, b) => (rank.get(a.name) ?? 1e9) - (rank.get(b.name) ?? 1e9) || a.name.localeCompare(b.name));
}

export function loadDeployments() {
  const base = path.join(ROOT, 'deployments');
  if (!fs.existsSync(base)) return [];
  return fs.readdirSync(base).filter((f) => f.endsWith('.yaml')).sort().map((f) => yamlFile(path.join(base, f)));
}

export function loadProblems() {
  const base = path.join(ROOT, 'problems');
  return dirs(base).map((slug) => {
    const dir = path.join(base, slug);
    const p = frontMatter(path.join(dir, 'problem.md'));
    const solutions = dirs(path.join(dir, 'solutions')).map((s) => {
      const sdir = path.join(dir, 'solutions', s);
      const sol = frontMatter(path.join(sdir, 'solution.md'));
      const agentic = yamlFile(path.join(sdir, 'agentic-solution.yaml'));
      return { slug: s, title: sol.data.title as string, html: sol.html, agentic, url: ghPath(sdir) };
    });
    return { slug, title: p.data.title as string, status: p.data.status as string, order: (p.data.order as number) ?? 1e9, html: p.html, solutions, url: ghPath(dir) };
  }).sort((a, b) => a.order - b.order || a.slug.localeCompare(b.slug));
}

export const parseRef = (ref: string) => {
  const [name, version] = ref.split('@');
  return { name, version };
};

export const issueUrl = (template: string) => `${REGISTRY_REPO}/issues/new?template=${template}.yml`;
export const textOf = (html: string) => html.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
