package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Toast
import androidx.fragment.app.Fragment
import com.solveunsolved.dgwms.databinding.FragmentPassesBinding
import com.solveunsolved.dgwms.model.ApprovalStatus
import com.solveunsolved.dgwms.model.PassType
import com.solveunsolved.dgwms.repository.GateRepository

class PassesFragment : Fragment() {

    private var _binding: FragmentPassesBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentPassesBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        val passTypes = listOf("Gate Pass (One-off Exit)", "Green Pass (Multi-Site Staff)", "Missing ID Temporary Pass")
        val adapter = ArrayAdapter(requireContext(), android.R.layout.simple_spinner_item, passTypes)
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
        binding.spPassType.adapter = adapter

        refreshPassesList()

        binding.btnCreatePass.setOnClickListener {
            val personId = binding.etPassPersonId.text.toString().trim()
            val reason = binding.etPassReason.text.toString().trim()

            if (personId.isEmpty() || reason.isEmpty()) {
                Toast.makeText(requireContext(), "Please fill Person ID and Reason", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }

            val selectedType = when (binding.spPassType.selectedItemPosition) {
                1 -> PassType.GREEN_PASS
                2 -> PassType.MISSING_ID
                else -> PassType.GATE_PASS
            }

            val pass = GateRepository.createGatePass(selectedType, personId, listOf("Site 1", "Site 2"), reason, ApprovalStatus.PENDING)
            Toast.makeText(requireContext(), "Pass ${pass.passId} Submitted for Manager Approval!", Toast.LENGTH_SHORT).show()

            binding.etPassPersonId.setText("")
            binding.etPassReason.setText("")
            refreshPassesList()
        }
    }

    private fun refreshPassesList() {
        val list = GateRepository.getPasses()
        val sb = StringBuilder()
        if (list.isEmpty()) {
            sb.append("No active authorization passes.")
        } else {
            for (p in list) {
                sb.append("Pass ID: ").append(p.passId)
                    .append(" | ").append(p.passType.name)
                    .append(" | Person: ").append(p.personId)
                    .append(" | Status: ").append(p.approvalStatus.name)
                    .append("\n")
            }
        }
        binding.tvPassesList.text = sb.toString()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
