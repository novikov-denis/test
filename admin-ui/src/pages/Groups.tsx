import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Search, Plus, Edit2, Trash2, Users } from 'lucide-react'
import { getGroups, createGroup, updateGroup, deleteGroup, getGroupUsers } from '../services/api'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import type { Group, User } from '../types'

export default function Groups() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingGroup, setEditingGroup] = useState<Group | null>(null)
  const [viewingGroupUsers, setViewingGroupUsers] = useState<Group | null>(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['groups', { page, search }],
    queryFn: () => getGroups({ page, per_page: 20, search: search || undefined }),
  })

  const { data: groupUsers } = useQuery({
    queryKey: ['group-users', viewingGroupUsers?.id],
    queryFn: () => getGroupUsers(viewingGroupUsers!.id),
    enabled: !!viewingGroupUsers,
  })

  const createMutation = useMutation({
    mutationFn: createGroup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['groups'] })
      setShowCreateModal(false)
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Group> }) =>
      updateGroup(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['groups'] })
      setEditingGroup(null)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteGroup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['groups'] })
    },
  })

  const handleDelete = (group: Group) => {
    if (confirm(`Удалить группу "${group.name}"?`)) {
      deleteMutation.mutate(group.id)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Группы</h1>
          <p className="text-gray-500 mt-1">
            Управление группами пользователей
          </p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Создать группу
        </button>
      </div>

      {/* Search */}
      <div className="card mb-6">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Поиск по названию..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="input pl-10"
          />
        </div>
      </div>

      {/* Groups Grid */}
      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </div>
      ) : data?.items.length === 0 ? (
        <div className="card text-center py-12 text-gray-500">
          Группы не найдены
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-6">
            {data?.items.map((group) => (
              <div key={group.id} className="card">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-semibold text-gray-900">{group.name}</h3>
                    {group.description && (
                      <p className="text-sm text-gray-500 mt-1">
                        {group.description}
                      </p>
                    )}
                  </div>
                  <span
                    className={`badge ${
                      group.is_active ? 'badge-success' : 'badge-danger'
                    }`}
                  >
                    {group.is_active ? 'Активна' : 'Неактивна'}
                  </span>
                </div>

                {group.group_type && (
                  <div className="text-sm text-gray-500 mb-4">
                    Тип: {group.group_type}
                  </div>
                )}

                <button
                  onClick={() => setViewingGroupUsers(group)}
                  className="flex items-center gap-2 text-blue-600 hover:text-blue-800 text-sm mb-4"
                >
                  <Users className="w-4 h-4" />
                  {group.user_count} пользователей
                </button>

                <div className="flex items-center gap-2 pt-4 border-t border-gray-100">
                  <button
                    onClick={() => setEditingGroup(group)}
                    className="btn btn-secondary flex-1 flex items-center justify-center gap-2"
                  >
                    <Edit2 className="w-4 h-4" />
                    Редактировать
                  </button>
                  <button
                    onClick={() => handleDelete(group)}
                    className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="card p-0">
            <Pagination
              page={page}
              perPage={20}
              total={data?.total || 0}
              onPageChange={setPage}
            />
          </div>
        </>
      )}

      {/* Create Group Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Создать группу"
      >
        <GroupForm
          onSubmit={(data) => createMutation.mutate(data)}
          isLoading={createMutation.isPending}
        />
      </Modal>

      {/* Edit Group Modal */}
      <Modal
        isOpen={!!editingGroup}
        onClose={() => setEditingGroup(null)}
        title="Редактировать группу"
      >
        {editingGroup && (
          <GroupForm
            group={editingGroup}
            onSubmit={(data) =>
              updateMutation.mutate({ id: editingGroup.id, data })
            }
            isLoading={updateMutation.isPending}
          />
        )}
      </Modal>

      {/* View Group Users Modal */}
      <Modal
        isOpen={!!viewingGroupUsers}
        onClose={() => setViewingGroupUsers(null)}
        title={`Пользователи группы "${viewingGroupUsers?.name}"`}
      >
        <GroupUsersView users={groupUsers || []} />
      </Modal>
    </div>
  )
}

function GroupForm({
  group,
  onSubmit,
  isLoading,
}: {
  group?: Group
  onSubmit: (data: Partial<Group>) => void
  isLoading: boolean
}) {
  const [name, setName] = useState(group?.name || '')
  const [description, setDescription] = useState(group?.description || '')
  const [groupType, setGroupType] = useState(group?.group_type || '')
  const [isActive, setIsActive] = useState(group?.is_active ?? true)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      name,
      description: description || null,
      group_type: groupType || null,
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
          placeholder="Название группы"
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
          rows={3}
          placeholder="Описание группы"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Тип группы
        </label>
        <input
          type="text"
          value={groupType}
          onChange={(e) => setGroupType(e.target.value)}
          className="input"
          placeholder="team, department, project..."
        />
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
          Группа активна
        </label>
      </div>

      <div className="flex justify-end gap-3 pt-4">
        <button type="submit" disabled={isLoading} className="btn btn-primary">
          {isLoading ? 'Сохранение...' : group ? 'Сохранить' : 'Создать'}
        </button>
      </div>
    </form>
  )
}

function GroupUsersView({ users }: { users: User[] }) {
  if (users.length === 0) {
    return (
      <p className="text-center text-gray-500 py-4">
        В группе нет пользователей
      </p>
    )
  }

  return (
    <div className="space-y-2 max-h-96 overflow-y-auto">
      {users.map((user) => (
        <div
          key={user.id}
          className="flex items-center justify-between p-3 rounded-lg border border-gray-200"
        >
          <div>
            <div className="font-medium text-gray-900">
              {user.first_name} {user.last_name}
            </div>
            {user.username && (
              <div className="text-sm text-gray-500">@{user.username}</div>
            )}
          </div>
          <div className="flex items-center gap-2">
            {user.role && (
              <span className="badge badge-info">{user.role}</span>
            )}
            <span
              className={`badge ${
                user.notifications_enabled ? 'badge-success' : 'badge-warning'
              }`}
            >
              {user.notifications_enabled ? 'Уведомл. вкл.' : 'Уведомл. выкл.'}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}
