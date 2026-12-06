package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.solveunsolved.dgwms.databinding.FragmentControlTowerBinding
import com.solveunsolved.dgwms.network.ApiClient
import com.solveunsolved.dgwms.repository.GateRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class ControlTowerFragment : Fragment() {

    private var _binding: FragmentControlTowerBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentControlTowerBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        refreshData()
    }

    override fun onResume() {
        super.onResume()
        refreshData()
    }

    private fun refreshData() {
        val summary = GateRepository.getSummary()
        binding.tvSite1Count.text = summary.site1Confirmed.toString()
        binding.tvSite2Count.text = summary.site2Confirmed.toString()
        binding.tvInTransitCount.text = summary.betweenSites.toString()
        binding.tvOutsideCount.text = summary.outsidePremises.toString()
        binding.tvWarningsCount.text = summary.warnings.toString()
        binding.tvExceptionsCount.text = summary.exceptions.toString()
        binding.tvOpenRgpCount.text = summary.openRgp.toString()

        val journeys = GateRepository.getJourneys()
        val sb = StringBuilder()
        if (journeys.isEmpty()) {
            sb.append("No active movements.")
        } else {
            for (j in journeys) {
                sb.append("ID: ").append(j.personId)
                    .append(" | Type: ").append(j.movementType.name)
                    .append(" | From: ").append(j.sourceSite)
                    .append(" | Status: ").append(j.status.name)
                    .append("\n")
            }
        }
        binding.tvLiveFeed.text = sb.toString()

        viewLifecycleOwner.lifecycleScope.launch(Dispatchers.IO) {
            try {
                val res = ApiClient.service.getControlTowerSummary()
                if (res.isSuccessful && res.body() != null) {
                    val remote = res.body()!!
                    remote.movements?.forEach { rm ->
                        if (rm.status == "Completed") {
                            GateRepository.markJourneyCompleted(rm.id)
                        }
                    }
                    withContext(Dispatchers.Main) {
                        if (_binding != null && isAdded) {
                            binding.tvSite1Count.text = remote.site1Confirmed.toString()
                            binding.tvSite2Count.text = remote.site2Confirmed.toString()
                            binding.tvInTransitCount.text = remote.betweenSites.toString()
                            binding.tvOutsideCount.text = remote.outsidePremises.toString()
                            binding.tvWarningsCount.text = remote.warnings.toString()
                            binding.tvExceptionsCount.text = remote.exceptions.toString()
                            binding.tvOpenRgpCount.text = remote.openRgp.toString()

                            val updatedJourneys = GateRepository.getJourneys()
                            val updatedSb = StringBuilder()
                            if (updatedJourneys.isEmpty()) {
                                updatedSb.append("No active movements.")
                            } else {
                                for (j in updatedJourneys) {
                                    updatedSb.append("ID: ").append(j.personId)
                                        .append(" | Type: ").append(j.movementType.name)
                                        .append(" | From: ").append(j.sourceSite)
                                        .append(" | Status: ").append(j.status.name)
                                        .append("\n")
                                }
                            }
                            binding.tvLiveFeed.text = updatedSb.toString()
                        }
                    }
                }
            } catch (_: Exception) {
                // Keep displaying local summary metrics if offline
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
