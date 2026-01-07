import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Edit2, Trash2, Power, PowerOff } from 'lucide-react'
import {
  getNotificationRules,
  createNotificationRule,
  updateNotificationRule,
  deleteNotificationRule,
  getGroups,
} from '../services/api'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import type { NotificationRule, Group } from '../types'

const EVENT_TYPES = [
  { value: 'issue.created', label: 'Задача создана' },
  { value: 'issue.updated', label: 'Задача обновлена' },
  { value: 'issue.deleted', label: 'Задача удалена' },
  { value: 'comment.created', label: 'Комментарий добавлен' },
  { value: 'comment.updated', label: 'Комментарий изменён' },
  { value: 'comment.deleted', label: 'Комментарий удалён' },
]

export default function NotificationRules() {
  const [page, setPage] = useState(1)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingRule, setEditingRule] = useState<NotificationRule | null>(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['notification-rules', { page }],
    queryFn: () => getNotificationRules({ page, per_page: 20 }),
  })

  const { data: groupsData } = useQuery({
    queryKey: ['groups', { page: 1, per_page: 100 }],
    queryFn: () => getGroups({ page: 1, per_page: 100 }),
  })

  const createMutation = useMutation({
    mutationFn: createNotificationRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-rules'] })
      setShowCreateModal(false)
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<NotificationRule> }) =>
      updateNotificationRule(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-rules'] })
      setEditingRule(null)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteNotificationRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-rules'] })
    },
  })

  const handleDelete = (rule: NotificationRule) => {
    if (confirm(`Удалить правило "${rule.name}"?`)) {
      deleteMutation.mutate(rule.id)
    }
  }

  const handleToggleActive = (rule: NotificationRule) => {
    updateMutation.mutate({
      id: rule.id,
      data: { is_active: !rule.is_active },
    })
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Правила уведомлений</h1>
          <p className="text-gray-500 mt-1">
            Настройка правил отправки уведомлений
          </p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Создать правило
        </button>
      </div>

      {/* Rules Table */}
      <div className="card p-0 overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          </div>
        ) : data?.items.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            Правила не найдены. Создайте первое правило уведомлений.
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="table-header">Название</th>
                    <th className="table-header">Тип события</th>
                    <th className="table-header">Очередь</th>
                    <th className="table-header">Группа</th>
                    <th className="table-header">Статус</th>
                    <th className="table-header">Действия</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {data?.items.map((rule) => (
                    <tr key={rule.id} className="hover:bg-gray-50">
                      <td className="table-cell">
                        <div>
                          <div className="font-medium text-gray-900">
                            {rule.name}
                          </div>
                          {rule.description && (
                            <div className="text-sm text-gray-500">
                              {rule.description}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="table-cell">
                        {rule.event_type ? (
                          <span className="badge badge-info">
                            {EVENT_TYPES.find((e) => e.value === rule.event_type)
                              ?.label || rule.event_type}
                          </span>
                        ) : (
                          <span className="text-gray-400">Все события</span>
                        )}
                      </td>
                      <td className="table-cell">
                        {rule.queue_key || (
                          <span className="text-gray-400">Все очереди</span>
                        )}
                      </td>
                      <td className="table-cell">
                        {rule.group_name || (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="table-cell">
                        <span
                          className={`badge ${
                            rule.is_active ? 'badge-success' : 'badge-danger'
                          }`}
                        >
                          {rule.is_active ? 'Активно' : 'Неактивно'}
                        </span>
                      </td>
                      <td className="table-cell">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => setEditingRule(rule)}
                            className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg"
                            title="Редактировать"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleToggleActive(rule)}
                            className={`p-2 rounded-lg ${
                              rule.is_active
                                ? 'text-gray-400 hover:text-red-600 hover:bg-red-50'
                                : 'text-gray-400 hover:text-green-600 hover:bg-green-50'
                            }`}
                            title={rule.is_active ? 'Деактивировать' : 'Активировать'}
                          >
                            {rule.is_active ? (
                              <PowerOff className="w-4 h-4" />
                            ) : (
                              <Power className="w-4 h-4" />
                            )}
                          </button>
                          <button
                            onClick={() => handleDelete(rule)}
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

      {/* Create Rule Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Создать правило"
      >
        <NotificationRuleForm
          groups={groupsData?.items || []}
          onSubmit={(data) => createMutation.mutate(data)}
          isLoading={createMutation.isPending}
        />
      </Modal>

      {/* Edit Rule Modal */}
      <Modal
        isOpen={!!editingRule}
        onClose={() => setEditingRule(null)}
        title="Редактировать правило"
      >
        {editingRule && (
          <NotificationRuleForm
            rule={editingRule}
            groups={groupsData?.items || []}
            onSubmit={(data) =>
              updateMutation.mutate({ id: editingRule.id, data })
            }
            isLoading={updateMutation.isPending}
          />
        )}
      </Modal>
    </div>
  )
}

function NotificationRuleForm({
  rule,
  groups,
  onSubmit,
  isLoading,
}: {
  rule?: NotificationRule
  groups: Group[]
  onSubmit: (data: Partial<NotificationRule>) => void
  isLoading: boolean
}) {
  const [name, setName] = useState(rule?.name || '')
  const [description, setDescription] = useState(rule?.description || '')
  const [eventType, setEventType] = useState(rule?.event_type || '')
  const [queueKey, setQueueKey] = useState(rule?.queue_key || '')
  const [priority, setPriority] = useState(rule?.priority || '')
  const [issueType, setIssueType] = useState(rule?.issue_type || '')
  const [groupId, setGroupId] = useState(rule?.group_id?.toString() || '')
  const [messageTemplate, setMessageTemplate] = useState(rule?.message_template || '')
  const [isActive, setIsActive] = useState(rule?.is_active ?? true)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      name,
      description: description || null,
      event_type: eventType || null,
      queue_key: queueKey || null,
      priority: priority || null,
      issue_type: issueType || null,
      group_id: groupId ? parseInt(groupId) : null,
      message_template: messageTemplate || null,
      is_active: isActive,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Название *
        </label>
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="input"
          placeholder="Название правила"
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Описание
        </label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="input"
          rows={2}
          placeholder="Описание правила"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Тип события
          </label>
          <select
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="input"
          >
            <option value="">Все события</option>
            {EVENT_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Очередь
          </label>
          <input
            type="text"
            value={queueKey}
            onChange={(e) => setQueueKey(e.target.value)}
            className="input"
            placeholder="SUPPORT, CONTENT..."
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Приоритет
          </label>
          <input
            type="text"
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="input"
            placeholder="critical, high, normal..."
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Тип задачи
          </label>
          <input
            type="text"
            value={issueType}
            onChange={(e) => setIssueType(e.target.value)}
            className="input"
            placeholder="task, bug, story..."
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Группа получателей *
        </label>
        <select
          value={groupId}
          onChange={(e) => setGroupId(e.target.value)}
          className="input"
          required
        >
          <option value="">Выберите группу</option>
          {groups.map((group) => (
            <option key={group.id} value={group.id}>
              {group.name} ({group.user_count} польз.)
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Шаблон сообщения
        </label>
        <textarea
          value={messageTemplate}
          onChange={(e) => setMessageTemplate(e.target.value)}
          className="input font-mono text-sm"
          rows={4}
          placeholder="Оставьте пустым для стандартного шаблона.&#10;Доступные переменные: {event}, {issue_key}, {issue_summary}, {queue}, {priority}, {status}, {author}, {assignee}"
        />
        <p className="text-xs text-gray-500 mt-1">
          Переменные: {'{event}'}, {'{issue_key}'}, {'{issue_summary}'}, {'{queue}'}, {'{priority}'}, {'{status}'}, {'{author}'}, {'{assignee}'}
        </p>
      </div>

      <div className="flex items-center gap-2">
        <input
          type="checkbox"
          id="is_active"
          checked={isActive}
          onChange={(e) => setIsActive(e.target.checked)}
          className="w-4 h-4 text-blue-600 rounded border-gray-300"
        />
        <label htmlFor="is_active" className="text-sm text-gray-700">
          Правило активно
        </label>
      </div>

      <div className="flex justify-end gap-3 pt-4">
        <button type="submit" disabled={isLoading} className="btn btn-primary">
          {isLoading ? 'Сохранение...' : rule ? 'Сохранить' : 'Создать'}
        </button>
      </div>
    </form>
  )
}
