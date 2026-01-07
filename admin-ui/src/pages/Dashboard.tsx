import { useQuery } from '@tanstack/react-query'
import {
  Users,
  FolderKanban,
  Bell,
  FileText,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  Send,
} from 'lucide-react'
import { getUsers, getGroups, getNotificationRules, getTrackerStats, testWebhook } from '../services/api'
import { useState } from 'react'

export default function Dashboard() {
  const [testMessage, setTestMessage] = useState<string | null>(null)

  const { data: usersData } = useQuery({
    queryKey: ['users', { page: 1, per_page: 1 }],
    queryFn: () => getUsers({ page: 1, per_page: 1 }),
  })

  const { data: groupsData } = useQuery({
    queryKey: ['groups', { page: 1, per_page: 1 }],
    queryFn: () => getGroups({ page: 1, per_page: 1 }),
  })

  const { data: rulesData } = useQuery({
    queryKey: ['notification-rules', { page: 1, per_page: 1 }],
    queryFn: () => getNotificationRules({ page: 1, per_page: 1 }),
  })

  const { data: stats } = useQuery({
    queryKey: ['tracker-stats'],
    queryFn: getTrackerStats,
  })

  const handleTestWebhook = async () => {
    try {
      const result = await testWebhook()
      setTestMessage(`Тестовый запрос создан (ID: ${result.request_id})`)
      setTimeout(() => setTestMessage(null), 5000)
    } catch {
      setTestMessage('Ошибка при создании тестового запроса')
      setTimeout(() => setTestMessage(null), 5000)
    }
  }

  const summaryCards = [
    {
      title: 'Пользователи',
      value: usersData?.total || 0,
      icon: Users,
      color: 'bg-blue-500',
    },
    {
      title: 'Группы',
      value: groupsData?.total || 0,
      icon: FolderKanban,
      color: 'bg-green-500',
    },
    {
      title: 'Правила уведомлений',
      value: rulesData?.total || 0,
      icon: Bell,
      color: 'bg-purple-500',
    },
    {
      title: 'Всего запросов',
      value: stats?.total_requests || 0,
      icon: FileText,
      color: 'bg-orange-500',
    },
  ]

  const statsCards = [
    {
      title: 'Обработано',
      value: stats?.processed_requests || 0,
      icon: CheckCircle,
      color: 'text-green-600',
      bg: 'bg-green-50',
    },
    {
      title: 'Ошибки',
      value: stats?.failed_requests || 0,
      icon: AlertCircle,
      color: 'text-red-600',
      bg: 'bg-red-50',
    },
    {
      title: 'Уведомлений отправлено',
      value: stats?.total_notifications_sent || 0,
      icon: Send,
      color: 'text-blue-600',
      bg: 'bg-blue-50',
    },
  ]

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Дашборд</h1>
          <p className="text-gray-500 mt-1">
            Обзор системы уведомлений Яндекс Трекера
          </p>
        </div>
        <button
          onClick={handleTestWebhook}
          className="btn btn-primary flex items-center gap-2"
        >
          <TrendingUp className="w-4 h-4" />
          Тестовый запрос
        </button>
      </div>

      {testMessage && (
        <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg text-blue-700">
          {testMessage}
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {summaryCards.map((card) => (
          <div key={card.title} className="card">
            <div className="flex items-center gap-4">
              <div
                className={`${card.color} w-12 h-12 rounded-xl flex items-center justify-center`}
              >
                <card.icon className="w-6 h-6 text-white" />
              </div>
              <div>
                <p className="text-sm text-gray-500">{card.title}</p>
                <p className="text-2xl font-bold text-gray-900">{card.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {statsCards.map((card) => (
          <div key={card.title} className={`card ${card.bg}`}>
            <div className="flex items-center gap-4">
              <card.icon className={`w-8 h-8 ${card.color}`} />
              <div>
                <p className="text-sm text-gray-500">{card.title}</p>
                <p className={`text-xl font-bold ${card.color}`}>{card.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Stats by Event Type and Queue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* By Event Type */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            По типу события
          </h3>
          {stats?.requests_by_event_type &&
          Object.keys(stats.requests_by_event_type).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(stats.requests_by_event_type).map(
                ([type, count]) => (
                  <div
                    key={type}
                    className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0"
                  >
                    <span className="text-gray-600">{type}</span>
                    <span className="font-semibold text-gray-900">{count}</span>
                  </div>
                )
              )}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-4">Нет данных</p>
          )}
        </div>

        {/* By Queue */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            По очереди
          </h3>
          {stats?.requests_by_queue &&
          Object.keys(stats.requests_by_queue).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(stats.requests_by_queue).map(([queue, count]) => (
                <div
                  key={queue}
                  className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0"
                >
                  <span className="text-gray-600">{queue}</span>
                  <span className="font-semibold text-gray-900">{count}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-4">Нет данных</p>
          )}
        </div>
      </div>
    </div>
  )
}
