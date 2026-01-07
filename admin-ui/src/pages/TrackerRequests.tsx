import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Search, Eye, Trash2, Filter, X } from 'lucide-react'
import { getTrackerRequests, deleteTrackerRequest } from '../services/api'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import type { TrackerRequest } from '../types'

export default function TrackerRequests() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [eventFilter, setEventFilter] = useState('')
  const [queueFilter, setQueueFilter] = useState('')
  const [processedFilter, setProcessedFilter] = useState<string>('')
  const [viewingRequest, setViewingRequest] = useState<TrackerRequest | null>(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['tracker-requests', { page, search, eventFilter, queueFilter, processedFilter }],
    queryFn: () =>
      getTrackerRequests({
        page,
        per_page: 20,
        issue_key: search || undefined,
        event_type: eventFilter || undefined,
        queue_key: queueFilter || undefined,
        is_processed: processedFilter === '' ? undefined : processedFilter === 'true',
      }),
  })

  const deleteMutation = useMutation({
    mutationFn: deleteTrackerRequest,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tracker-requests'] })
    },
  })

  const handleDelete = (request: TrackerRequest) => {
    if (confirm(`Удалить запрос ${request.issue_key || request.id}?`)) {
      deleteMutation.mutate(request.id)
    }
  }

  const clearFilters = () => {
    setSearch('')
    setEventFilter('')
    setQueueFilter('')
    setProcessedFilter('')
    setPage(1)
  }

  const hasFilters = search || eventFilter || queueFilter || processedFilter

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Запросы трекера</h1>
          <p className="text-gray-500 mt-1">
            История входящих вебхуков из Яндекс Трекера
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="card mb-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="relative lg:col-span-2">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Поиск по ключу задачи..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              className="input pl-10"
            />
          </div>

          <select
            value={eventFilter}
            onChange={(e) => {
              setEventFilter(e.target.value)
              setPage(1)
            }}
            className="input"
          >
            <option value="">Все события</option>
            <option value="issue.created">Создание задачи</option>
            <option value="issue.updated">Обновление задачи</option>
            <option value="comment.created">Комментарий</option>
          </select>

          <input
            type="text"
            placeholder="Очередь"
            value={queueFilter}
            onChange={(e) => {
              setQueueFilter(e.target.value)
              setPage(1)
            }}
            className="input"
          />

          <select
            value={processedFilter}
            onChange={(e) => {
              setProcessedFilter(e.target.value)
              setPage(1)
            }}
            className="input"
          >
            <option value="">Все статусы</option>
            <option value="true">Обработанные</option>
            <option value="false">Необработанные</option>
          </select>
        </div>

        {hasFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <button
              onClick={clearFilters}
              className="text-sm text-blue-600 hover:text-blue-800 flex items-center gap-1"
            >
              <X className="w-4 h-4" />
              Сбросить фильтры
            </button>
          </div>
        )}
      </div>

      {/* Requests Table */}
      <div className="card p-0 overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          </div>
        ) : data?.items.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            Запросы не найдены
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="table-header">Задача</th>
                    <th className="table-header">Событие</th>
                    <th className="table-header">Очередь</th>
                    <th className="table-header">Автор</th>
                    <th className="table-header">Статус</th>
                    <th className="table-header">Дата</th>
                    <th className="table-header">Действия</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {data?.items.map((request) => (
                    <tr key={request.id} className="hover:bg-gray-50">
                      <td className="table-cell">
                        <div>
                          <div className="font-medium text-gray-900">
                            {request.issue_key || '—'}
                          </div>
                          {request.issue_summary && (
                            <div className="text-sm text-gray-500 truncate max-w-xs">
                              {request.issue_summary}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="table-cell">
                        <span className="badge badge-info">
                          {getEventLabel(request.event_type)}
                        </span>
                      </td>
                      <td className="table-cell">
                        {request.queue_key ? (
                          <span className="font-mono text-sm">
                            {request.queue_key}
                          </span>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="table-cell">
                        {request.author_login || (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="table-cell">
                        <div className="flex flex-col gap-1">
                          {request.processing_error ? (
                            <span className="badge badge-danger">Ошибка</span>
                          ) : request.is_processed ? (
                            <span className="badge badge-success">Обработан</span>
                          ) : (
                            <span className="badge badge-warning">В очереди</span>
                          )}
                          {request.notifications_sent > 0 && (
                            <span className="text-xs text-gray-500">
                              {request.notifications_sent} уведомл.
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="table-cell">
                        <div className="text-sm">
                          {formatDate(request.received_at)}
                        </div>
                      </td>
                      <td className="table-cell">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => setViewingRequest(request)}
                            className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg"
                            title="Просмотр"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(request)}
                            className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                            title="Удалить"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={page}
              perPage={20}
              total={data?.total || 0}
              onPageChange={setPage}
            />
          </>
        )}
      </div>

      {/* View Request Modal */}
      <Modal
        isOpen={!!viewingRequest}
        onClose={() => setViewingRequest(null)}
        title={`Запрос ${viewingRequest?.issue_key || viewingRequest?.id}`}
      >
        {viewingRequest && <RequestDetails request={viewingRequest} />}
      </Modal>
    </div>
  )
}

function RequestDetails({ request }: { request: TrackerRequest }) {
  const [showRaw, setShowRaw] = useState(false)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="text-sm text-gray-500">Событие</label>
          <div className="font-medium">{getEventLabel(request.event_type)}</div>
        </div>
        <div>
          <label className="text-sm text-gray-500">Статус</label>
          <div>
            {request.processing_error ? (
              <span className="badge badge-danger">Ошибка</span>
            ) : request.is_processed ? (
              <span className="badge badge-success">Обработан</span>
            ) : (
              <span className="badge badge-warning">В очереди</span>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="text-sm text-gray-500">Ключ задачи</label>
          <div className="font-medium font-mono">{request.issue_key || '—'}</div>
        </div>
        <div>
          <label className="text-sm text-gray-500">Очередь</label>
          <div className="font-medium">{request.queue_name || request.queue_key || '—'}</div>
        </div>
      </div>

      {request.issue_summary && (
        <div>
          <label className="text-sm text-gray-500">Тема</label>
          <div className="font-medium">{request.issue_summary}</div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="text-sm text-gray-500">Автор</label>
          <div className="font-medium">{request.author_login || '—'}</div>
        </div>
        <div>
          <label className="text-sm text-gray-500">Исполнитель</label>
          <div className="font-medium">{request.assignee_login || '—'}</div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="text-sm text-gray-500">Тип</label>
          <div className="font-medium">{request.issue_type || '—'}</div>
        </div>
        <div>
          <label className="text-sm text-gray-500">Приоритет</label>
          <div className="font-medium">{request.issue_priority || '—'}</div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="text-sm text-gray-500">Получено</label>
          <div className="font-medium">{formatDate(request.received_at)}</div>
        </div>
        <div>
          <label className="text-sm text-gray-500">Уведомлений отправлено</label>
          <div className="font-medium">{request.notifications_sent}</div>
        </div>
      </div>

      {request.processing_error && (
        <div>
          <label className="text-sm text-gray-500">Ошибка</label>
          <div className="text-red-600 text-sm p-2 bg-red-50 rounded-lg">
            {request.processing_error}
          </div>
        </div>
      )}

      <div className="pt-4 border-t border-gray-200">
        <button
          onClick={() => setShowRaw(!showRaw)}
          className="text-sm text-blue-600 hover:text-blue-800"
        >
          {showRaw ? 'Скрыть' : 'Показать'} исходные данные
        </button>

        {showRaw && request.raw_payload && (
          <pre className="mt-2 p-4 bg-gray-100 rounded-lg text-xs overflow-auto max-h-64">
            {JSON.stringify(request.raw_payload, null, 2)}
          </pre>
        )}
      </div>
    </div>
  )
}

function getEventLabel(eventType: string | null): string {
  const labels: Record<string, string> = {
    'issue.created': 'Создание',
    'issue.updated': 'Обновление',
    'issue.deleted': 'Удаление',
    'comment.created': 'Комментарий',
    'comment.updated': 'Изм. коммент.',
    'comment.deleted': 'Удал. коммент.',
  }
  return labels[eventType || ''] || eventType || 'Неизвестно'
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
