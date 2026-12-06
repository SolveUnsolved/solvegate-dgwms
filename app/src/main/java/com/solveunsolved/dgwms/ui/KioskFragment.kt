package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import com.solveunsolved.dgwms.databinding.FragmentKioskBinding
import com.solveunsolved.dgwms.model.MovementType
import com.solveunsolved.dgwms.repository.GateRepository

class KioskFragment : Fragment() {

    private var _binding: FragmentKioskBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentKioskBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        binding.btnInterSite.setOnClickListener {
            processMovement(MovementType.INTER_SITE, "Site 1", "Site 2")
        }

        binding.btnOfficial.setOnClickListener {
            processMovement(MovementType.OFFICIAL, "Site 1", "External Vendor")
        }

        binding.btnMeal.setOnClickListener {
            processMovement(MovementType.MEAL, "Site 1", "Site 1")
        }

        binding.btnPersonal.setOnClickListener {
            processMovement(MovementType.PERSONAL, "Site 1", "Outside")
        }

        binding.btnEmergency.setOnClickListener {
            processMovement(MovementType.EMERGENCY, "Site 1", "Hospital / Emergency")
        }
    }

    private var lastProcessTime = 0L

    private fun processMovement(type: MovementType, source: String, dest: String?) {
        val now = System.currentTimeMillis()
        if (now - lastProcessTime < 1000) return
        lastProcessTime = now

        val personId = binding.etPersonId.text.toString().trim()
        if (personId.isEmpty()) {
            Toast.makeText(requireContext(), "Please enter/scan Person ID", Toast.LENGTH_SHORT).show()
            return
        }

        // EHS Alcohol BAC Safety Clearance Check
        if (GateRepository.isPersonUnfitForDuty(personId)) {
            Toast.makeText(requireContext(), "🚨 ENTRY DENIED: Worker $personId is flagged UNFIT FOR DUTY by EHS Breathalyzer Check!", Toast.LENGTH_LONG).show()
            binding.tvKioskStatus.visibility = View.VISIBLE
            binding.tvKioskStatus.text = "🚨 ENTRY DENIED: EHS BAC Restricted Worker ($personId)"
            binding.etPersonId.setText("")
            binding.etPersonId.requestFocus()
            return
        }

        // Pass Authorization & Green Pass Clearance Check
        val passes = GateRepository.getPasses()
        val hasActivePass = passes.any { 
            it.personId.equals(personId, ignoreCase = true) && 
            (it.approvalStatus == com.solveunsolved.dgwms.model.ApprovalStatus.APPROVED)
        }
        val isDefaultPreAuthorized = personId.equals("E1027", ignoreCase = true) || personId.equals("E1142", ignoreCase = true)

        if (!hasActivePass && !isDefaultPreAuthorized && type != MovementType.MEAL && type != MovementType.EMERGENCY) {
            Toast.makeText(requireContext(), "⚠️ PASS AUTHORIZATION REQUIRED: Request generated for Manager Approval for $personId", Toast.LENGTH_LONG).show()
            GateRepository.createGatePass(
                com.solveunsolved.dgwms.model.PassType.GATE_PASS,
                personId,
                listOf(source, dest ?: "Outside"),
                "Auto-Generated Kiosk Exit Authorization (${type.name})",
                com.solveunsolved.dgwms.model.ApprovalStatus.PENDING
            )
            binding.tvKioskStatus.visibility = View.VISIBLE
            binding.tvKioskStatus.text = "⚠️ PASS REQUIRED: Pass Request GP Generated for $personId (Awaiting Manager Approval)"
            binding.etPersonId.setText("")
            binding.etPersonId.requestFocus()
            return
        }

        val j = GateRepository.recordPunch(personId, type, source, dest)
        binding.tvKioskStatus.visibility = View.VISIBLE
        binding.tvKioskStatus.text = "✓ MOVEMENT LOGGED SUCCESSFUL: $personId (${j.movementType.name}) OUT at Gate 1"
        
        GateRepository.checkSyncStatus { pending ->
            if (_binding != null) {
                val syncStatus = if (pending > 0) " [Offline Saved: $pending Pending Sync]" else " [Cloud Synced ✓]"
                binding.tvKioskStatus.text = binding.tvKioskStatus.text.toString() + syncStatus
            }
        }

        // Auto-clear input field for next worker in queue to achieve single-tap workflow
        binding.etPersonId.setText("")
        binding.etPersonId.requestFocus()

        Toast.makeText(requireContext(), "Movement Logged for $personId", Toast.LENGTH_SHORT).show()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
