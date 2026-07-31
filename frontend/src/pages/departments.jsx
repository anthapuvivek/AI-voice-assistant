// pages/departments.jsx
import React, { useEffect, useState } from 'react';
import { chatService } from '../services/chatservice';
import { 
  Building, 
  PhoneForwarded, 
  Plus, 
  Trash2, 
  Edit2, 
  Check, 
  X, 
  Loader2 
} from 'lucide-react';
import toast from 'react-hot-toast';

export const Departments = () => {
  const [departments, setDepartments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isEditingId, setIsEditingId] = useState(null);
  const [nameInput, setNameInput] = useState('');
  const [phoneInput, setPhoneInput] = useState('');
  const [isAdding, setIsAdding] = useState(false);

  const fetchDepts = async () => {
    try {
      setLoading(true);
      const res = await chatService.getDepartments();
      setDepartments(res);
    } catch (err) {
      toast.error(err.message || 'Failed to load department mappings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDepts();
  }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!nameInput || !phoneInput) return;

    try {
      const res = await chatService.addDepartment(nameInput, phoneInput);
      toast.success(`Department '${nameInput}' added successfully.`);
      setDepartments(prev => [...prev, res]);
      setNameInput('');
      setPhoneInput('');
      setIsAdding(false);
    } catch (err) {
      toast.error(err.message || 'Failed to add department mapping.');
    }
  };

  const handleUpdate = async (id) => {
    if (!nameInput || !phoneInput) return;

    try {
      const res = await chatService.updateDepartment(id, nameInput, phoneInput);
      toast.success('Department mapping updated.');
      setDepartments(prev => prev.map(d => d.id === id ? res : d));
      setIsEditingId(null);
      setNameInput('');
      setPhoneInput('');
    } catch (err) {
      toast.error(err.message || 'Failed to update department mapping.');
    }
  };

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete call forwarding routing for '${name}'?`)) return;

    try {
      await chatService.deleteDepartment(id);
      toast.success('Forwarding route deleted.');
      setDepartments(prev => prev.filter(d => d.id !== id));
    } catch (err) {
      toast.error(err.message || 'Failed to delete route.');
    }
  };

  const startEdit = (d) => {
    setIsEditingId(d.id);
    setNameInput(d.name);
    setPhoneInput(d.phone_number);
    setIsAdding(false);
  };

  const cancelEdit = () => {
    setIsEditingId(null);
    setNameInput('');
    setPhoneInput('');
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header with Add Button */}
      <div className="flex justify-between items-center bg-slate-900/40 p-4 border border-slate-800/80 rounded-xl">
        <div>
          <h3 className="text-base font-bold text-slate-100 flex items-center gap-2">
            <Building size={18} className="text-violet-400" /> College Department Mappings
          </h3>
          <p className="text-xs text-slate-400 mt-1">Configure extension phone numbers for voice receptionist call forwards.</p>
        </div>
        
        {!isAdding && isEditingId === null && (
          <button
            onClick={() => setIsAdding(true)}
            className="px-4 py-2 bg-violet-600 hover:bg-violet-500 text-white rounded-lg text-sm font-semibold flex items-center gap-1.5 transition"
          >
            <Plus size={16} /> Add Forwarding Route
          </button>
        )}
      </div>

      {/* Add New Department Form */}
      {isAdding && (
        <form onSubmit={handleAdd} className="glass rounded-xl p-6 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-2 uppercase">Department Name</label>
            <input
              type="text"
              placeholder="e.g. Admissions Office"
              required
              value={nameInput}
              onChange={(e) => setNameInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg glass-input text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-2 uppercase">Phone/Extension Number</label>
            <input
              type="text"
              placeholder="e.g. +15550100"
              required
              value={phoneInput}
              onChange={(e) => setPhoneInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg glass-input text-sm"
            />
          </div>
          <div className="flex gap-3">
            <button
              type="submit"
              className="flex-1 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg font-semibold text-sm flex items-center justify-center gap-1.5 transition"
            >
              <Check size={16} /> Save Route
            </button>
            <button
              type="button"
              onClick={() => setIsAdding(false)}
              className="py-2 px-4 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg font-semibold text-sm transition"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Mappings Table */}
      <div className="glass rounded-xl p-6">
        {loading ? (
          <div className="flex justify-center py-10">
            <Loader2 className="w-8 h-8 text-violet-500 animate-spin" />
          </div>
        ) : departments.length === 0 ? (
          <p className="text-sm text-slate-500 text-center py-6">No forwarding routes configured. Incoming calls will dial receptionist by default.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-semibold">
                  <th className="py-3 px-4">Department Name</th>
                  <th className="py-3 px-4">Dialing Extension</th>
                  <th className="py-3 px-4 text-center">Actions</th>
                </tr>
              </thead>
              <tbody>
                {departments.map((d) => {
                  const isEditing = isEditingId === d.id;
                  return (
                    <tr key={d.id} className="border-b border-slate-800/50 hover:bg-slate-800/20 transition">
                      <td className="py-3.5 px-4 font-semibold text-slate-100">
                        {isEditing ? (
                          <input
                            type="text"
                            value={nameInput}
                            onChange={(e) => setNameInput(e.target.value)}
                            className="px-3 py-1.5 rounded-lg glass-input text-sm w-full max-w-xs"
                          />
                        ) : (
                          d.name
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-slate-300 font-mono">
                        {isEditing ? (
                          <input
                            type="text"
                            value={phoneInput}
                            onChange={(e) => setPhoneInput(e.target.value)}
                            className="px-3 py-1.5 rounded-lg glass-input text-sm w-full max-w-xs"
                          />
                        ) : (
                          <span className="flex items-center gap-1.5">
                            <PhoneForwarded size={14} className="text-violet-400" />
                            {d.phone_number}
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        {isEditing ? (
                          <div className="flex justify-center gap-3">
                            <button
                              onClick={() => handleUpdate(d.id)}
                              className="p-1.5 text-emerald-400 hover:bg-emerald-500/10 rounded-lg"
                              title="Save Changes"
                            >
                              <Check size={16} />
                            </button>
                            <button
                              onClick={cancelEdit}
                              className="p-1.5 text-rose-400 hover:bg-rose-500/10 rounded-lg"
                              title="Cancel Edit"
                            >
                              <X size={16} />
                            </button>
                          </div>
                        ) : (
                          <div className="flex justify-center gap-3">
                            <button
                              onClick={() => startEdit(d)}
                              disabled={isAdding || isEditingId !== null}
                              className="p-2 text-slate-500 hover:text-violet-400 rounded-lg hover:bg-violet-500/10 transition disabled:opacity-30"
                              title="Edit Forward Extension"
                            >
                              <Edit2 size={16} />
                            </button>
                            <button
                              onClick={() => handleDelete(d.id, d.name)}
                              disabled={isAdding || isEditingId !== null}
                              className="p-2 text-slate-500 hover:text-rose-400 rounded-lg hover:bg-rose-500/10 transition disabled:opacity-30"
                              title="Delete route"
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
export default Departments;
