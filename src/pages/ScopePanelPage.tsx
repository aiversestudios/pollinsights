import { useParams } from 'react-router-dom'
import Breadcrumbs from '../components/Breadcrumbs'
import ScopeTabs from '../components/ScopeTabs'
import IssuesPanel from '../panels/IssuesPanel'
import PromisesPanel from '../panels/PromisesPanel'
import RoadmapPanel from '../panels/RoadmapPanel'
import JobsPanel from '../panels/JobsPanel'
import TalkingPointsPanel from '../panels/TalkingPointsPanel'
import { loadDistrictsGeo } from '../data'
import { useAsync } from '../useAsync'

const LABEL = { issues: 'Issues & Trends', promises: 'Promises vs Delivery', roadmap: 'Roadmap (If Given Power)', jobs: 'Jobs (Booth to State)', talking: 'Talking Points' }
export default function ScopePanelPage({ kind }: { kind: keyof typeof LABEL }) {
  const { slug } = useParams()
  const dg = useAsync(loadDistrictsGeo, [])
  const dname = slug ? dg.data?.features.find(f => f.properties.slug === slug)?.properties.name ?? slug : undefined
  const crumbs = slug ? [{ label: 'Telangana', to: '/' }, { label: dname ?? slug, to: `/d/${slug}` }, { label: LABEL[kind] }] : [{ label: 'Telangana', to: '/' }, { label: LABEL[kind] }]
  return (
    <>
      <Breadcrumbs items={crumbs} />
      <ScopeTabs base={slug ? `/d/${slug}` : '/'} />
      {kind === 'issues' && <IssuesPanel />}
      {kind === 'promises' && <PromisesPanel />}
      {kind === 'roadmap' && <RoadmapPanel />}
      {kind === 'jobs' && <JobsPanel district={slug} />}
      {kind === 'talking' && <TalkingPointsPanel />}
    </>
  )
}
