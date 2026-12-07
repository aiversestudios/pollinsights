import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Counts } from '../types'
import { fmt } from '../data'
import { axisStroke, gender, gridStroke, legendStyle, sky, tip } from '../theme'

export function AgeChart({ c }: { c: Counts }) {
  const data = ['18-22', '23-35', '36-60', '60+'].map(k => ({ band: k, voters: c.age[k] ?? 0 }))
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ left: 10, right: 10 }}>
        <CartesianGrid stroke={gridStroke} vertical={false} />
        <XAxis dataKey="band" stroke={axisStroke} />
        <YAxis stroke={axisStroke} tickFormatter={v => (v >= 1000 ? Math.round(v / 1000) + 'k' : String(v))} />
        <Tooltip {...tip} formatter={(v: any) => fmt(Number(v))} />
        <Bar dataKey="voters" fill={sky} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export function GenderChart({ c }: { c: Counts }) {
  const data = [
    { name: 'Women', value: c.female, color: gender.women },
    { name: 'Men', value: c.male, color: gender.men },
    { name: 'Third gender', value: c.third, color: gender.third },
  ].filter(d => d.value > 0)
  return (
    <ResponsiveContainer width="100%" height={240}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2} stroke="none">
          {data.map(d => <Cell key={d.name} fill={d.color} />)}
        </Pie>
        <Tooltip {...tip} formatter={(v: any) => fmt(Number(v))} />
        <Legend wrapperStyle={legendStyle} />
      </PieChart>
    </ResponsiveContainer>
  )
}
