package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import com.solveunsolved.dgwms.databinding.FragmentVisitorBinding
import com.solveunsolved.dgwms.repository.GateRepository

class VisitorFragment : Fragment() {

    private var _binding: FragmentVisitorBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentVisitorBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        refreshVisitorList()

        binding.btnCheckinVisitor.setOnClickListener {
            val name = binding.etVisitorName.text.toString().trim()
            val contact = binding.etContactNo.text.toString().trim()
            val company = binding.etCompany.text.toString().trim()
            val host = binding.etHostEmpId.text.toString().trim()
            val badge = binding.etBadgeNo.text.toString().trim()

            if (name.isEmpty() || contact.isEmpty() || host.isEmpty()) {
                Toast.makeText(requireContext(), "Please fill Name, Contact & Host ID", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }

            if (GateRepository.isVisitorBlacklisted(contact)) {
                Toast.makeText(requireContext(), "🚨 ENTRY DENIED: Visitor $name ($contact) is on Security Watchlist!", Toast.LENGTH_LONG).show()
                return@setOnClickListener
            }

            val helmet = if (binding.cbHelmet.isChecked) 1 else 0
            val shoes = if (binding.cbShoes.isChecked) 1 else 0
            val vest = if (binding.cbVest.isChecked) 1 else 0

            val v = GateRepository.addVisitor(name, contact, company, host, "Official Visit", badge, helmet, shoes, vest)
            Toast.makeText(requireContext(), "Visitor ${v.visitorName} Checked In!", Toast.LENGTH_SHORT).show()

            binding.etVisitorName.setText("")
            binding.etContactNo.setText("")
            binding.etBadgeNo.setText("")
            refreshVisitorList()
        }
    }

    private fun refreshVisitorList() {
        val list = GateRepository.getVisitors()
        val sb = StringBuilder()
        if (list.isEmpty()) {
            sb.append("No active visitors.")
        } else {
            for (v in list) {
                if (v.isInside) {
                    sb.append("ID: ").append(v.id)
                        .append(" | ").append(v.visitorName)
                        .append(" (").append(v.company).append(")")
                        .append(" | Host: ").append(v.hostEmpId)
                        .append(" | Badge: ").append(v.badgeNo)
                        .append("\n")
                }
            }
        }
        binding.tvVisitorList.text = sb.toString()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
