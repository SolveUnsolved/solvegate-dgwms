package com.solveunsolved.dgwms.ui

import android.os.Bundle
import android.view.inputmethod.InputMethodManager
import androidx.appcompat.app.AppCompatActivity
import androidx.fragment.app.Fragment
import com.solveunsolved.dgwms.R
import com.solveunsolved.dgwms.databinding.ActivityMainBinding
import com.solveunsolved.dgwms.repository.GateRepository

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        // Initialize local database repository
        GateRepository.initDatabase(applicationContext)

        // Default tab: Control Tower
        if (savedInstanceState == null) {
            loadFragment(ControlTowerFragment(), "tower")
        }

        binding.bottomNav.setOnItemSelectedListener { item ->
            val (fragment, tag) = when (item.itemId) {
                R.id.nav_tower -> Pair(ControlTowerFragment(), "tower")
                R.id.nav_kiosk -> Pair(KioskFragment(), "kiosk")
                R.id.nav_visitor -> Pair(VisitorFragment(), "visitor")
                R.id.nav_passes -> Pair(PassesFragment(), "passes")
                R.id.nav_material -> Pair(MaterialFragment(), "material")
                else -> Pair(null, null)
            }
            if (fragment != null && tag != null) {
                loadFragment(fragment, tag)
            } else {
                false
            }
        }
    }

    private fun loadFragment(fragment: Fragment, tag: String): Boolean {
        val current = supportFragmentManager.findFragmentById(R.id.fragmentContainer)
        if (current != null && current.tag == tag) {
            return true
        }

        val imm = getSystemService(INPUT_METHOD_SERVICE) as? InputMethodManager
        currentFocus?.windowToken?.let { imm?.hideSoftInputFromWindow(it, 0) }

        supportFragmentManager.beginTransaction()
            .replace(R.id.fragmentContainer, fragment, tag)
            .commit()
        return true
    }
}
