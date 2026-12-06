package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import com.solveunsolved.dgwms.databinding.FragmentMaterialBinding
import com.solveunsolved.dgwms.model.MaterialPassType
import com.solveunsolved.dgwms.repository.GateRepository

class MaterialFragment : Fragment() {

    private var _binding: FragmentMaterialBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentMaterialBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        refreshMaterialList()

        binding.btnCreateMaterialPass.setOnClickListener {
            val requester = binding.etRequester.text.toString().trim()
            val desc = binding.etMaterialDesc.text.toString().trim()
            val qty = binding.etQuantity.text.toString().trim()
            val responsible = binding.etResponsiblePerson.text.toString().trim()
            val vehicle = binding.etVehicleNo.text.toString().trim()

            if (requester.isEmpty() || desc.isEmpty() || qty.isEmpty() || responsible.isEmpty()) {
                Toast.makeText(requireContext(), "Please fill Requester, Description, Quantity & Responsible Person", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }

            val type = if (binding.rbRgp.isChecked) MaterialPassType.RGP else MaterialPassType.NRGP

            val mp = GateRepository.addMaterialPass(type, requester, desc, qty, responsible, vehicle)
            Toast.makeText(requireContext(), "Material Pass ${mp.passNo} Created!", Toast.LENGTH_SHORT).show()

            binding.etRequester.setText("")
            binding.etMaterialDesc.setText("")
            binding.etQuantity.setText("")
            binding.etResponsiblePerson.setText("")
            binding.etVehicleNo.setText("")
            refreshMaterialList()
        }

        binding.btnReturnMaterialPass.setOnClickListener {
            val passNo = binding.etReturnPassNo.text.toString().trim().uppercase()
            if (passNo.isEmpty()) {
                Toast.makeText(requireContext(), "Please enter Material Pass No.", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }

            val success = GateRepository.recordMaterialReturn(passNo)
            if (success) {
                Toast.makeText(requireContext(), "📦 Material Pass $passNo marked RETURNED!", Toast.LENGTH_SHORT).show()
                binding.etReturnPassNo.setText("")
                refreshMaterialList()
            } else {
                Toast.makeText(requireContext(), "Material Pass $passNo not found or already closed.", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun refreshMaterialList() {
        val list = GateRepository.getMaterialPasses()
        val sb = StringBuilder()
        if (list.isEmpty()) {
            sb.append("No material pass records.")
        } else {
            for (m in list) {
                sb.append("Pass No: ").append(m.passNo)
                    .append(" (").append(m.passType.name).append(")")
                    .append(" | ").append(m.materialDesc)
                    .append(" | Qty: ").append(m.quantity)
                    .append(" | Status: ").append(m.returnStatus.name)
                    .append("\n")
            }
        }
        binding.tvMaterialList.text = sb.toString()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
