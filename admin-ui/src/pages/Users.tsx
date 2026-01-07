import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Search, Plus, Edit2, Trash2, UserCheck, UserX } from 'lucide-react'
import { getUsers, updateUser, deleteUser, getGroups, addUserToGroup, removeUserFromGroup } from '../services/api'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import type { User, Group } from '../types'

export default function Users() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [editingUser, setEditingUser] = useState<User | null>(null)
  const [managingGroupsUser, setManagingGroupsUser] = useState<User | null>(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['users', { page, search }],
    queryFn: () => getUsers({ page, per_page: 20, search: search || undefined }),
  })

  const { data: groupsData } = useQuery({
    queryKey: ['groups', { page: 1, per_page: 100 }],
    queryFn: () => getGroups({ page: 1, per_page: 100 }),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<User> }) =>
      updateUser(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setEditingUser(null)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteUser,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })

  const addToGroupMutation = useMutation({
    mutationFn: ({ userId, groupId }: { userId: number; groupId: number }) =>
      addUserToGroup(userId, groupId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })

  const removeFromGroupMutation = useMutation({
    mutationFn: ({ userId, groupId }: { userId: number; groupId: number }) =>
      removeUserFromGroup(userId, groupId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })

  const handleDelete = (user: User) => {
    if (confirm(`Удалить пользователя ${user.username || user.telegram_id}?`)) {
      deleteMutation.mutate(user.id)
    }
  }

  const handleToggleActive = (user: User) => {
    updateMutation.mutate({
      id: user.id,
      data: { is_active: !user.is_active },
    })
  }

  const handleToggleNotifications = (user: User) => {
    updateMutation.mutate({
      id: user.id,
      data: { notifications_enabled: !user.notifications_enabled },
    })
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Пользователи</h1>
          <p className="text-gray-500 mt-1">
            Управление пользователями бота
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="card mb-6">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Поиск по имени или username..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="input pl-10"
          />
        </div>
      </div>

      {/* Users Table */}
      <div className="card p-0 overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          </div>
        ) : data?.items.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            Пользователи не найдены
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="table-header">Пользователь</th>
                    <th className="table-header">Telegram ID</th>
                    <th className="table-header">Роль</th>
                    <th className="table-header">Группы</th>
                    <th className="table-header">Статус</th>
                    <th className="table-header">Действия</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {data?.items.map((user) => (
                    <tr key={user.id} className="hover:bg-gray-50">
                      <td className="table-cell">
                        <div>
                          <div className="font-medium text-gray-900">
                            {user.first_name} {user.last_name}
                          </div>
                          {user.username && (
                            <div className="text-gray-500">@{user.username}</div>
                          )}
                        </div>
                      </td>
                      <td className="table-cell font-mono text-sm">
                        {user.telegram_id}
                      </td>
                      <td className="table-cell">
                        {user.role || (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="table-cell">
                        <button
                          onClick={() => setManagingGroupsUser(user)}
                          className="text-blue-600 hover:text-blue-800"
                        >
                          {user.group_ids.length} групп
                        </button>
                      </td>
                      <td className="table-cell">
                        <div className="flex flex-col gap-1">
                          <span
                            className={`badge ${
                              user.is_active ? 'badge-success' : 'badge-danger'
                            }`}
                          >
                            {user.is_active ? 'Активен' : 'Неактивен'}
                          </span>
                          <span
                            className={`badge ${
                              user.notifications_enabled
                                ? 'badge-info'
                                : 'badge-warning'
                            }`}
                          >
                            {user.notifications_enabled
                              ? 'Уведомления вкл.'
                              : 'Уведомления выкл.'}
                          </span>
                        </div>
                      </td>
                      <td className="table-cell">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => setEditingUser(user)}
                            className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg"
                            title="Редактировать"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleToggleActive(user)}
                            className={`p-2 rounded-lg ${
                              user.is_active
                                ? 'text-gray-400 hover:text-red-600 hover:bg-red-50'
                                : 'text-gray-400 hover:text-green-600 hover:bg-green-50'
                            }`}
                            title={user.is_active ? 'Деактивировать' : 'Активировать'}
                          >
                            {user.is_active ? (
                              <UserX className="w-4 h-4" />
                            ) : (
                              <UserCheck className="w-4 h-4" />
                            )}
                          </button>
                          <button
                            onClick={() => handleDelete(user)}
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

      {/* Edit User Modal */}
      <Modal
        isOpen={!!editingUser}
        onClose={() => setEditingUser(null)}
        title="Редактировать пользователя"
      >
        {editingUser && (
          <EditUserForm
            user={editingUser}
            onSubmit={(data) => {
              updateMutation.mutate({ id: editingUser.id, data })
            }}
            isLoading={updateMutation.isPending}
          />
        )}
      </Modal>

      {/* Manage Groups Modal */}
      <Modal
        isOpen={!!managingGroupsUser}
        onClose={() => setManagingGroupsUser(null)}
        title="Управление группами"
      >
        {managingGroupsUser && (
          <ManageGroupsForm
            user={managingGroupsUser}
            groups={groupsData?.items || []}
            onAddToGroup={(groupId) => {
              addToGroupMutation.mutate({
                userId: managingGroupsUser.id,
                groupId,
              })
              setManagingGroupsUser({
                ...managingGroupsUser,
                group_ids: [...managingGroupsUser.group_ids, groupId],
              })
            }}
            onRemoveFromGroup={(groupId) => {
              removeFromGroupMutation.mutate({
                userId: managingGroupsUser.id,
                groupId,
              })
              setManagingGroupsUser({
                ...managingGroupsUser,
                group_ids: managingGroupsUser.group_ids.filter((id) => id !== groupId),
              })
            }}
          />
        )}
      </Modal>
    </div>
  )
}

function EditUserForm({
  user,
  onSubmit,
  isLoading,
}: {
  user: User
  onSubmit: (data: Partial<User>) => void
  isLoading: boolean
}) {
  const [role, setRole] = useState(user.role || '')
  const [notificationsEnabled, setNotificationsEnabled] = useState(
    user.notifications_enabled
  )

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      role: role || null,
      notifications_enabled: notificationsEnabled,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Роль
        </label>
        <input
          type="text"
          value={role}
          onChange={(e) => setRole(e.target.value)}
          className="input"
          placeholder="bizdev, content, developer..."
        />
      </div>

      <div className="flex items-center gap-2">
        <input
          type="checkbox"
          id="notifications"
          checked={notificationsEnabled}
          onChange={(e) => setNotificationsEnabled(e.target.checked)}
          className="w-4 h-4 text-blue-600 rounded border-gray-300"
        />
        <label htmlFor="notifications" className="text-sm text-gray-700">
          Уведомления включены
        </label>
      </div>

      <div className="flex justify-end gap-3 pt-4">
        <button type="submit" disabled={isLoading} className="btn btn-primary">
          {isLoading ? 'Сохранение...' : 'Сохранить'}
        </button>
      </div>
    </form>
  )
}

function ManageGroupsForm({
  user,
  groups,
  onAddToGroup,
  onRemoveFromGroup,
}: {
  user: User
  groups: Group[]
  onAddToGroup: (groupId: number) => void
  onRemoveFromGroup: (groupId: number) => void
}) {
  const userGroupIds = new Set(user.group_ids)

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-500">
        Выберите группы для пользователя {user.username || user.first_name}
      </p>

      <div className="space-y-2 max-h-64 overflow-y-auto">
        {groups.map((group) => {
          const isInGroup = userGroupIds.has(group.id)
          return (
            <div
              key={group.id}
              className={`flex items-center justify-between p-3 rounded-lg border ${
                isInGroup
                  ? 'border-blue-200 bg-blue-50'
                  : 'border-gray-200 hover:bg-gray-50'
              }`}
            >
              <div>
                <div className="font-medium text-gray-900">{group.name}</div>
                {group.description && (
                  <div className="text-sm text-gray-500">{group.description}</div>
                )}
              </div>
              <button
                onClick={() =>
                  isInGroup
                    ? onRemoveFromGroup(group.id)
                    : onAddToGroup(group.id)
                }
                className={`btn text-sm ${
                  isInGroup ? 'btn-danger' : 'btn-primary'
                }`}
              >
                {isInGroup ? 'Удалить' : 'Добавить'}
              </button>
            </div>
          )
        })}
      </div>
    </div>
  )
}
